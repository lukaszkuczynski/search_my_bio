# Motivation
Make the one CV template.

Write once, send anywhere.

# Offline generator
## Basic usage
Create the CV offline by running 
```bash
python cv_generator.py
```
First you have to have your file defined.  Please create 
`life_tasks.yml` file.  You can use the template here

## Profiling
You can define CV profiles using `profiles.yml` file.  Then the generated CV will contain only selected projects, in the order of the profile's `active` list (commercial and private projects are still printed in separate sections).
The exemplary profiles definition file is included in the repo.

Choose a profile with `-p <name>`. Without it, the first profile in the file is used. If there is no profiles file, all projects are included.
