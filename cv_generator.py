import yaml
import jinja2
import os
from wordcloud import WordCloud
import argparse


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


def filter_projects_if_needed(projects, params):
    # without an explicit profile a missing or empty profiles file means no filtering
    if not params.profile and not os.path.exists(params.profilefile):
        return projects, []
    with open(params.profilefile, encoding='utf8') as f:
        doc = yaml.load(f, Loader=yaml.FullLoader) or {}
    if not params.profile and not doc:
        return projects, []
    # default to the first profile defined in the file
    profile_name = params.profile or next(iter(doc))
    if not profile_name in doc:
        raise Exception("Profile '%s' is not available in a profiles definition file." % profile_name)
    all_project_names = set(project['name'] for project in projects)
    filtered = projects
    if 'active' in doc[profile_name]:
        # projects are printed in the order of the active list
        active_order = {name: position for position, name in enumerate(doc[profile_name]['active'])}
        filtered = sorted(
            (project for project in projects if project['name'] in active_order),
            key=lambda project: active_order[project['name']],
        )
    if 'inactive' in doc[profile_name]:
        inactive_projects_names = set(doc[profile_name]['inactive'])
        filtered = [project for project in projects if project['name'] not in inactive_projects_names]
    filtered_names = set(project['name'] for project in filtered)
    irrelevant_names = all_project_names - filtered_names
    irrelevant = [project for project in projects if project['name'] in irrelevant_names]
    return filtered, irrelevant


def generate(params):
    fname = args.file
    template_path = params.template
    # the output is named after the template, e.g. templates/full_cv_template.html -> exports/full_cv_template.html
    os.makedirs(EXPORTS_DIR, exist_ok=True)
    fname_out = os.path.join(EXPORTS_DIR, os.path.basename(template_path))
    with open(fname, encoding='utf8') as f:
        doc = yaml.load(f, Loader=yaml.FullLoader)
        commercial_original = doc['Projects']['Commercial']
        commercial, commercial_irrelevant = filter_projects_if_needed(commercial_original, params)
        private_original = doc['Projects'].get('Private') or []
        private, private_irrelevant = filter_projects_if_needed(private_original, params)
        # a certificate is printed unless it is marked with `active: false`
        active_certs = [cert for cert in doc['Education'].get('certificates') or [] if cert.get('active', True)]
        sorted_certs = sorted(active_certs, key=lambda a:a['completed'], reverse=True)
        # commercial_projects_hidden = len(commercial_original) - len(commercial)
        # private_projects_hidden = len(private_original) - len(private)
        cloud(doc, os.path.join(EXPORTS_DIR, CLOUD_FILE_NAME))
        context = {
            'commercial_projects' : commercial,
            'private_projects': private,
            'certificates': sorted_certs,
            'general': doc['General'],
            'project_url': GITHUB_URL,
            'skill_cloud_url': CLOUD_FILE_NAME,
            'commercial_projects_irrelevant': commercial_irrelevant,
            'private_projects_irrelevant': private_irrelevant,
        }
        out = jinja_render(template_path, context)
        with open(fname_out, 'wb') as fout:
            fout.write(out.encode('utf-8'))


# def arguments():

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("-p", "--profile", help="profile, which will filter projects according to the application needs (default: first one in the profiles file)")
    parser.add_argument("-f", "--file", help="YAML path containing your projects", default='life_tasks.yml')
    parser.add_argument("-pf", "--profilefile", help="Profile YAML path with profiles", default='profiles.yml')
    parser.add_argument("-t", "--template", help="HTML template path; the CV is written to %s/<template file name>" % EXPORTS_DIR, default=DEFAULT_TEMPLATE)
    args = parser.parse_args()
    generate(args)
