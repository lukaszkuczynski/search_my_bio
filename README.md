# Motivation
Make the one CV template.

Write once, send anywhere.

# Offline generator
## Basic usage
Create the CV offline by running 
```bash
python cv_generator.py
```
Templates live in `templates/` (choose one with `-t`, default `templates/full_cv_template.html`). The CV is written to `exports/cv_<profile name>.html`, together with the skill cloud image (without a profiles file it is named after the template). Generating the same profile with another template overwrites it.
First you have to have your file defined.  Please create 
`life_tasks.yml` file.  You can use the template here

A certificate marked with `active: false` is left out of the CV. So is an expired one, that is with the `expired` month (`YYYY-MM`) in the past; add `--show-expired` to print expired certificates anyway. If none are left, the Education section is omitted.

## Experience chart
Add an `Experience` section to `life_tasks.yml` to print a timeline bar chart: the x axis shows calendar years, each bar spans the period of experience, and its length in years is printed next to it. Each key is the name of a technology or language, with the subkeys `started` (`YYYY-MM`) and optionally `finished`; without it you are still gaining experience. Records with `type: language` are listed under Languages, the others under Technologies. Each record is one continuous period. A profile can change records in its `overrides` section.
```yaml
Experience:
  Python:
    type: language
    started: 2015-01
```

## Profiling
You can define CV profiles using `profiles.yml` file.  Then the generated CV will contain only selected projects, in the order of the profile's `active` list (commercial and private projects are still printed in separate sections).
The exemplary profiles definition file is included in the repo.

Choose a profile with `-p <name>`. Without it, the first profile in the file is used. If there is no profiles file, all projects are included.

## Sections
The experience chart is printed by default, the skills list is not. A profile can change each of them:
```yaml
platform:
  sections:
    skills: true
    experience: false   # the timeline chart; projects are still printed
```

## Overrides
A profile can have an `overrides` section, which changes what is printed without editing `life_tasks.yml`. It follows the structure of that file, and only the keys mentioned there are changed. Projects and certificates are addressed by their `name`.
```yaml
platform:
  overrides:
    General:
      title: Data Platform Engineer
      twitter:            # an empty value removes the element
    Projects:
      Commercial:
        Data platform observability:
          description: Built monitoring for data pipelines.
    Education:
      certificates:
        AWS Certified Developer - Associate:
          active: false
```
A list, such as `technologies`, is replaced as a whole. A project or certificate name which does not exist is reported as an error. In the profile's `active` and `inactive` lists use the names from `life_tasks.yml`, unless you override a project's `name`, in which case use the new one.
