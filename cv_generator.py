import yaml
import jinja2
import os
from wordcloud import WordCloud
import argparse
import re
from collections import Counter
from datetime import date
from urllib.parse import unquote


CLOUD_FILE_NAME="cloud.png"
EXPORTS_DIR="exports"
DEFAULT_TEMPLATE="templates/full_cv_template.html"
GITHUB_URL="https://github.com/lukaszkuczynski/search_my_bio"

def jinja_render(tpl_path, context):
    path, filename = os.path.split(tpl_path)
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(path or './')
    ).get_template(filename).render(context=context)


def cloud(doc, path):
    tags = []
    for project in doc['Projects']['Commercial']:
        if 'technologies' in project:
            tags.extend([x for x in project['technologies']])
    # for project_name in doc['Projects']['Private']:
    #     if 'technologies' in doc['Projects']['Private'][project_name]:
    #         tags.extend([x for x in doc['Projects']['Private'][project_name]['technologies']])
    wc = WordCloud(background_color="white", max_words=2000, contour_width=3, contour_color='steelblue')
    wc.generate(' '.join(tags))
    wc.to_file(path)


def load_profile(params):
    """return the name and the definition of the chosen profile; the name is None without a profile"""
    # without an explicit profile a missing or empty profiles file means no filtering
    if not params.profile and not os.path.exists(params.profilefile):
        return None, {}
    with open(params.profilefile, encoding='utf8') as f:
        doc = yaml.load(f, Loader=yaml.FullLoader) or {}
    if not params.profile and not doc:
        return None, {}
    # default to the first profile defined in the file
    profile_name = params.profile or next(iter(doc))
    if not profile_name in doc:
        raise Exception("Profile '%s' is not available in a profiles definition file." % profile_name)
    return profile_name, doc[profile_name] or {}


def enabled_sections(profile):
    """sections which a profile can switch on or off; by default only the experience chart is printed"""
    sections = {'skills': False, 'experience': True}
    chosen = profile.get('sections') or {}
    unknown = set(chosen) - set(sections)
    if unknown:
        raise Exception("Unknown section %s, available: %s" % (', '.join(sorted(unknown)), ', '.join(sections)))
    sections.update(chosen)
    return sections


def is_named_list(value):
    return isinstance(value, list) and all(isinstance(item, dict) and 'name' in item for item in value)


def apply_overrides(original, overrides, path='overrides'):
    """
    Return a copy of `original` with the keys mentioned in `overrides` replaced.
    Mappings are merged key by key, and lists of named items (projects, certificates) are addressed by name.
    Any other value replaces the original one; an empty value removes it from the CV.
    """
    if is_named_list(original) and isinstance(overrides, dict):
        unknown = set(overrides) - set(item['name'] for item in original)
        if unknown:
            raise Exception("%s: no item named %s" % (path, ', '.join("'%s'" % name for name in sorted(unknown))))
        return [
            apply_overrides(item, overrides.get(item['name']) or {}, "%s.%s" % (path, item['name']))
            for item in original
        ]
    if isinstance(original, dict) and isinstance(overrides, dict):
        result = dict(original)
        for key, value in overrides.items():
            if value is None:
                result.pop(key, None)
            else:
                result[key] = apply_overrides(original.get(key), value, "%s.%s" % (path, key))
        return result
    return overrides


def filter_projects_if_needed(projects, profile):
    all_project_names = set(project['name'] for project in projects)
    filtered = projects
    if 'active' in profile:
        # projects are printed in the order of the active list
        active_order = {name: position for position, name in enumerate(profile['active'])}
        filtered = sorted(
            (project for project in projects if project['name'] in active_order),
            key=lambda project: active_order[project['name']],
        )
    if 'inactive' in profile:
        inactive_projects_names = set(profile['inactive'])
        filtered = [project for project in projects if project['name'] not in inactive_projects_names]
    filtered_names = set(project['name'] for project in filtered)
    irrelevant_names = all_project_names - filtered_names
    irrelevant = [project for project in projects if project['name'] in irrelevant_names]
    return filtered, irrelevant


MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def month_label(value):
    """'2023-07' -> 'Jul 2023'"""
    year, month = str(value).split('-')[:2]
    return "%s %s" % (MONTHS[int(month) - 1], year)


def period(project):
    started = month_label(project['started'])
    if project.get('finished'):
        return "%s \u2013 %s" % (started, month_label(project['finished']))
    if project.get('ongoing'):
        return "%s \u2013 Present" % started
    return started


def bullets(description):
    """split a description into sentences, so it can be printed as bullets"""
    parts = re.split(r'(?<=[.;])\s+(?=[A-Z])', ' '.join(str(description).split()))
    return [part.rstrip('.') for part in parts if part]


def experience(projects):
    """projects in reverse chronological order, with printable period and bullets"""
    def end(p):
        return '9999-12' if p.get('ongoing') else str(p.get('finished') or p['started'])
    ordered = sorted(projects, key=lambda p: (end(p), str(p['started'])), reverse=True)
    return [dict(p, period=period(p), bullets=bullets(p.get('description', ''))) for p in ordered]


def employers(shown, everything, positions=None):
    """shown projects grouped by employer (newest employer first); an employer's period spans all its projects"""
    def end(p):
        return '9999-12' if p.get('ongoing') else str(p.get('finished') or p['started'])
    groups = {}
    for project in experience(shown):
        groups.setdefault(project.get('employer') or 'Other', []).append(project)
    result = []
    for name, projects in groups.items():
        own = [p for p in everything if (p.get('employer') or 'Other') == name]
        first = min(str(p['started']) for p in own)
        last = max(end(p) for p in own)
        result.append({
            'name': name,
            'position': (positions or {}).get(name),
            'period': "%s \u2013 %s" % (month_label(first), 'Present' if last == '9999-12' else month_label(last)),
            'last': last,
            'projects': projects,
        })
    return sorted(result, key=lambda e: e['last'], reverse=True)


def is_expired(cert):
    """a certificate is valid until the end of its `expired` month"""
    return bool(cert.get('expired')) and str(cert['expired'])[:7] < date.today().strftime('%Y-%m')


def experience_chart(records, today=None):
    """
    Timeline bars for the `Experience` records on a shared axis of years:
    languages first, the longest experience first.
    """
    if not records:
        return None
    today = today or date.today()

    def months(value):
        year, month = (str(value).split('-') + ['1'])[:2]
        return int(year) * 12 + int(month) - 1

    # the axis starts in January of the first year and ends after the current year
    first_year = min(int(str(record['started'])[:4]) for record in records.values())
    axis_start = first_year * 12
    axis_length = (today.year + 1) * 12 - axis_start

    def position(month_count):
        return round(100 * month_count / axis_length, 2)

    groups = {'Languages': [], 'Technologies': []}
    for name, record in records.items():
        finished = record.get('finished')
        started = months(record['started'])
        duration = max((months(finished) if finished else months(today)) - started, 0)
        title = 'Languages' if record.get('type') == 'language' else 'Technologies'
        groups[title].append({
            'name': name,
            'months': duration,
            'years': '<1 yr' if duration < 12 else '%d yr%s' % (duration // 12, 's' if duration >= 24 else ''),
            'period': "%s \u2013 %s" % (str(record['started'])[:4], str(finished)[:4] if finished else 'now'),
            'left': position(started - axis_start),
            'width': position(duration),
        })
    for items in groups.values():
        items.sort(key=lambda item: item['months'], reverse=True)
    # at most 5 labels, so they also fit in a narrow column
    step = -(-(today.year + 1 - first_year) // 5)
    return {
        'groups': [{'title': title, 'items': items} for title, items in groups.items() if items],
        'ticks': [
            {'year': year, 'left': position((year - first_year) * 12)}
            for year in range(first_year, today.year + 1, step)
        ],
    }


def contacts(general):
    result = []
    for key, label in (('linkedin', 'LinkedIn'), ('github', 'GitHub'), ('blog', 'Blog')):
        if general.get(key):
            text = unquote(re.sub(r'^https?://(www\.)?', '', general[key])).rstrip('/')
            result.append({'label': label, 'href': general[key], 'text': text})
    return result


def top_skills(projects, limit=14):
    counter = Counter(tech for p in projects for tech in dict.fromkeys(p.get('technologies') or []))
    return [name for name, _ in counter.most_common(limit)]


def earlier_experience(projects):
    if not projects:
        return None
    counter = Counter(tech for p in projects for tech in dict.fromkeys(p.get('technologies') or []))
    years = [str(p['started'])[:4] for p in projects] + [str(p.get('finished') or p['started'])[:4] for p in projects]
    return {
        'from': min(years), 'to': max(years), 'count': len(projects),
        'technologies': [name for name, _ in counter.most_common(6)],
    }


def generate(params):
    fname = args.file
    template_path = params.template
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    with open(fname, encoding='utf8') as f:
        doc = yaml.load(f, Loader=yaml.FullLoader)
        profile_name, profile = load_profile(params)
        # the output is named after the profile; without one, after the template
        out_name = "cv_%s.html" % profile_name if profile_name else os.path.basename(template_path)
        fname_out = os.path.join(EXPORTS_DIR, out_name)
        doc = apply_overrides(doc, profile.get('overrides') or {})
        sections = enabled_sections(profile)
        commercial_original = doc['Projects']['Commercial']
        commercial, commercial_irrelevant = filter_projects_if_needed(commercial_original, profile)
        private_original = doc['Projects'].get('Private') or []
        private, private_irrelevant = filter_projects_if_needed(private_original, profile)
        # a certificate is printed unless it is marked with `active: false` or it has expired
        active_certs = [
            dict(cert, date=str(cert.get('issued') or cert.get('completed') or ''))
            for cert in doc['Education'].get('certificates') or []
            if cert.get('active', True) and (params.show_expired or not is_expired(cert))
        ]
        sorted_certs = sorted(active_certs, key=lambda cert: cert['date'], reverse=True)
        # commercial_projects_hidden = len(commercial_original) - len(commercial)
        # private_projects_hidden = len(private_original) - len(private)
        cloud(doc, os.path.join(EXPORTS_DIR, CLOUD_FILE_NAME))
        context = {
            'commercial_projects' : commercial,
            'private_projects': private,
            'certificates': sorted_certs,
            'general': doc['General'],
            'experience': experience(commercial),
            'experience_chart': experience_chart(doc.get('Experience') or {}) if sections['experience'] else None,
            'employers': employers(commercial, commercial_original, doc['General'].get('positions')),
            'contacts': contacts(doc['General']),
            'skills': (doc['General'].get('skills') or {'Technologies': top_skills(commercial)}) if sections['skills'] else {},
            'earlier': earlier_experience(commercial_irrelevant),
            'schools': [dict(school, name=name) for name, school in (doc['Education'].get('schools') or {}).items()],
            'project_url': GITHUB_URL,
            'skill_cloud_url': CLOUD_FILE_NAME,
            'commercial_projects_irrelevant': commercial_irrelevant,
            'private_projects_irrelevant': private_irrelevant,
        }
        out = jinja_render(template_path, context)
        with open(fname_out, 'wb') as fout:
            fout.write(out.encode('utf-8'))
        print("CV written to %s" % fname_out)


# def arguments():

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--profile", help="profile, which will filter projects according to the application needs (default: first one in the profiles file)")
    parser.add_argument("-f", "--file", help="YAML path containing your projects", default='life_tasks.yml')
    parser.add_argument("-pf", "--profilefile", help="Profile YAML path with profiles", default='profiles.yml')
    parser.add_argument("-t", "--template", help="HTML template path; the CV is written to %s/cv_<profile>.html" % EXPORTS_DIR, default=DEFAULT_TEMPLATE)
    parser.add_argument("--show-expired", action="store_true", help="print expired certificates too")
    args = parser.parse_args()
    generate(args)
