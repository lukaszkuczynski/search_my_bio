"""Create an HTML page listing all projects in a table with sortable columns."""
import argparse
import os

import jinja2
import yaml

TEMPLATE_FILE_NAME = "projects_table_template.html"


def load_projects(path):
    with open(path, encoding='utf8') as f:
        doc = yaml.safe_load(f)
    projects = []
    for group in doc['Projects'].values():
        for project in group or []:
            projects.append({
                # YAML gives strings for YYYY-MM and date objects for YYYY-MM-DD
                key: str(project.get(key) or '').strip()
                for key in ('name', 'employer', 'description', 'started', 'finished')
            })
    # newest first, this is how the page looks before any column is clicked
    return sorted(projects, key=lambda p: p['started'], reverse=True)


def filter_by_profile(projects, profiles_path, profile_name):
    with open(profiles_path, encoding='utf8') as f:
        profiles = yaml.safe_load(f) or {}
    if profile_name not in profiles:
        raise SystemExit("Profile '%s' is not available in %s." % (profile_name, profiles_path))
    profile = profiles[profile_name] or {}
    if 'active' in profile:
        active = set(profile['active'] or [])
        projects = [p for p in projects if p['name'] in active]
    if 'inactive' in profile:
        inactive = set(profile['inactive'] or [])
        projects = [p for p in projects if p['name'] not in inactive]
    return projects


def render(projects):
    template_dir = os.path.dirname(os.path.abspath(__file__))
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(template_dir), autoescape=True)
    return env.get_template(TEMPLATE_FILE_NAME).render(projects=projects)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--file", help="YAML path containing your projects", default='life_tasks.yml')
    parser.add_argument("-o", "--output", help="HTML file to create", default='out_projects.html')
    parser.add_argument("-p", "--profile", help="show only projects selected by this profile (default: all projects)")
    parser.add_argument("-pf", "--profilefile", help="Profile YAML path with profiles", default='profiles.yml')
    args = parser.parse_args()

    projects = load_projects(args.file)
    if args.profile:
        projects = filter_by_profile(projects, args.profilefile, args.profile)
    with open(args.output, 'w', encoding='utf8') as fout:
        fout.write(render(projects))
    print("%d projects written to %s" % (len(projects), args.output))
