"""Check that a profile in profiles.yml refers only to projects which exist in life_tasks.yml.

cv_generator.py silently skips an unknown name in `active`, so a typo drops a project from the CV.
Run from the repository root: pipenv run python .claude/skills/tailor-cv/check_profile.py <profile>
"""
import sys

import yaml


def unique_keys_loader():
    """YAML keeps only the last of two equal keys; fail instead, so a profile is not shadowed"""
    class Loader(yaml.SafeLoader):
        pass

    def mapping(loader, node):
        keys = [loader.construct_object(key, deep=True) for key, _ in node.value]
        duplicated = sorted({str(key) for key in keys if keys.count(key) > 1})
        if duplicated:
            raise SystemExit("Duplicated keys: %s" % ', '.join(duplicated))
        return loader.construct_mapping(node)

    Loader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    return Loader


def main(profile_name, projects_path='life_tasks.yml', profiles_path='profiles.yml'):
    with open(projects_path, encoding='utf8') as f:
        doc = yaml.safe_load(f)
    with open(profiles_path, encoding='utf8') as f:
        profiles = yaml.load(f, Loader=unique_keys_loader()) or {}
    if profile_name not in profiles:
        raise SystemExit("No profile '%s' in %s" % (profile_name, profiles_path))
    profile = profiles[profile_name] or {}
    renamed = {
        name: change['name']
        for group in ((profile.get('overrides') or {}).get('Projects') or {}).values()
        for name, change in (group or {}).items()
        if change and 'name' in change
    }
    known = {
        renamed.get(project['name'], project['name'])
        for group in doc['Projects'].values()
        for project in group or []
    }
    listed = (profile.get('active') or []) + (profile.get('inactive') or [])
    unknown = [name for name in listed if name not in known]
    if unknown:
        raise SystemExit("Unknown project names in '%s':\n  %s" % (profile_name, '\n  '.join(unknown)))
    print("Profile '%s' is OK: %d project names, all found." % (profile_name, len(listed)))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
