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
                for key in ('name', 'description', 'started', 'finished')
            })
    # newest first, this is how the page looks before any column is clicked
    return sorted(projects, key=lambda p: p['started'], reverse=True)


def render(projects):
    template_dir = os.path.dirname(os.path.abspath(__file__))
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(template_dir), autoescape=True)
    return env.get_template(TEMPLATE_FILE_NAME).render(projects=projects)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-f", "--file", help="YAML path containing your projects", default='life_tasks.yml')
    parser.add_argument("-o", "--output", help="HTML file to create", default='out_projects.html')
    args = parser.parse_args()

    projects = load_projects(args.file)
    with open(args.output, 'w', encoding='utf8') as fout:
        fout.write(render(projects))
    print("%d projects written to %s" % (len(projects), args.output))
