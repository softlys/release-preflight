# Release Preflight

Check a ZIP or JAR before sending it to a tester. This Python CLI catches packaging mistakes such as a missing mod descriptor, files that collide on another filesystem or unexpected local configuration. It reads the archive in place without extracting or running its contents.

![CLI transcript from the two included sample builds](examples/run.png)

## Try it locally

From the repository root, use Python 3.10 or later. No packages need to be installed.

```sh
python examples/build_samples.py
python release_preflight.py sample.jar --require META-INF/mods.toml
python release_preflight.py broken.zip --require README.md
```

The generator creates two new sample archives in the current folder. It refuses to overwrite existing files. The first is a JAR-shaped packaging fixture with no executable classes. The second intentionally fails four checks. The output above shows both runs.

## Add a build check

```sh
python release_preflight.py build.zip --require README.md --require docs/start.md --json
```

Run after packaging and before upload. Repeat `--require` for each exact file path. Use forward slashes and match case. A directory cannot satisfy a file requirement. JSON output contains `entries`, total uncompressed `bytes`, `crc_checked` and an ordered list of `issues` with a reason and path. A path can be null for a package-wide issue. Reports include file names, so keep them private if names are sensitive.

| Exit | Meaning |
| --- | --- |
| 0 | All policy checks and CRC reads passed |
| 1 | At least one policy or CRC check failed |
| 2 | Invalid invocation or an archive that could not be read |

## What it checks

1. **Bounds.** Stop before reading payloads when the central directory declares over 20,000 entries, more than 512 MiB uncompressed or an entry name longer than 1,024 characters.
2. **Paths.** Reject empty or relative path segments, reserved device names, trailing spaces or periods, and selected characters that cause trouble on Windows. Compare NFC-normalized, case-folded names for collisions and check whether a file would also have to be a parent directory.
3. **Packaging.** Report common editor folders, Git data, bytecode caches, local environment files and selected key file extensions. An explicit `.env.example` is allowed. Check for empty archives and missing required files.
4. **Integrity.** Accept stored or deflated regular files and ordinary directories. Flag named special entries, encrypted members and unsupported compression. After metadata passes, `ZipFile.testzip()` reads members to check headers and CRC values. If an earlier check fails, `crc_checked` remains false.

The filename policy is conservative. A public certificate or a documentation fixture may need human review. The utility does not examine file contents for credentials, validate signatures, emulate every filesystem or check game behavior. Use it on your own build outputs. Python reads the ZIP directory before the limits apply.

## Development

Run `python -m unittest -v`. Review [local verification](QA.md), [contribution notes](CONTRIBUTING.md) and [changes](CHANGELOG.md).
