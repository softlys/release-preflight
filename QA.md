# Verification

Twelve unittest cases passed locally on Windows with Python 3.10.0. Cases cover file requirements, ordinary JAR entries, a directory-only package, invalid paths, reserved names, Unicode collisions, parent file conflicts, local files, editor data, symlinks, size limits and the JSON CLI with intact, corrupted and unreadable input.

The sample commands in the README returned 0 for the two-entry package and 1 for the four-entry package. The latter reported a collision, an environment file, a reserved name and a missing requirement.

A separate integration run checked 16 locally built Forge JARs with `--require META-INF/mods.toml` and a four-entry Minecraft structure ZIP without extra requirements. Each package passed the file and CRC checks. These external builds are excluded from this repository. This check covers packaging only.

To repeat the portable tests, run `python -m unittest -v` and the sample commands. The GitHub workflow defines jobs for two Python versions. Local results apply to the environment above.
