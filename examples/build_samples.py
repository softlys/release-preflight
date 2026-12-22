"""Make one passing JAR-shaped ZIP and one broken release package for the CLI demo."""

from zipfile import ZIP_DEFLATED, ZipFile

with ZipFile("sample.jar", "x", ZIP_DEFLATED) as z:
    z.writestr("META-INF/mods.toml", "# sample metadata")
    z.writestr("assets/demo/lang/en_us.json", "{}")

with ZipFile("broken.zip", "x", ZIP_DEFLATED) as z:
    z.writestr("docs/Start.txt", "setup")
    z.writestr("docs/start.txt", "different file")
    z.writestr(".env", "# empty sample")
    z.writestr("assets/NUL.png", b"")
