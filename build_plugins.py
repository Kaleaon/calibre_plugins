"""Build every plugin zip into dist/. Shared modules from common/ are bundled into the plugins that use them.

Each plugin also gets a companion metadata-source zip (see SOURCES): Calibre registers exactly one plugin per
zip — the first Plugin subclass in its __init__.py — so a plugin cannot be both an InterfaceAction and a
Metadata Source in one zip. The source zip reuses the plugin's own search/fetch modules (listed in
SOURCE_FILES) under a different import name, with the <plugin>_source folder's __init__.py (a Source
subclass) in place of the plugin's, plus common/metakit.py.

The fanfic plugin also bundles the FanFicFare library and the third-party packages it imports. Those come from the Python
environment running this script (`pip install fanficfare`); if they are missing that one zip is skipped with a message.
"""

import re
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
SHARED = [
    "storykit.py",
    "guikit.py",
    "libkit.py",
    "task_queue.py",
    "queue_ui.py",
    "error_handler.py",
    "opml_kit.py",
    "log_utils.py",
    "tree_utils.py",
    "metakit.py",
]
PLUGINS = {
    "TakeoutBookFixer.zip": ("plugin", "takeout_book_fixer", SHARED, False),
    "EpubPromoScrubber.zip": ("scrubber_plugin", "epub_promo_scrubber", SHARED, False),
    "MetabodsDownloader.zip": ("metabods", "metabods_downloader", SHARED, False),
    "NiftyDownloader.zip": ("nifty", "nifty_downloader", SHARED, False),
    "StoryCollectionTagger.zip": (
        "tagger",
        "story_collection_tagger",
        ["guikit.py", "error_handler.py", "log_utils.py", "tree_utils.py", "metakit.py"],
        False,
    ),
    "FanficDownloader.zip": ("fanfic", "fanfic_downloader", SHARED, True),
    "RedditStoryFollower.zip": ("reddit", "reddit_follower", SHARED, False),
    "GeminiLibraryFixer.zip": (
        "gemini",
        "gemini_library_fixer",
        [
            "storykit.py",
            "guikit.py",
            "error_handler.py",
            "log_utils.py",
            "tree_utils.py",
            "metakit.py",
        ],
        False,
    ),
    "ClaudeLibraryFixer.zip": (
        "claude",
        "claude_library_fixer",
        [
            "storykit.py",
            "guikit.py",
            "error_handler.py",
            "log_utils.py",
            "tree_utils.py",
            "metakit.py",
        ],
        False,
    ),
    "MuseLibraryFixer.zip": (
        "muse",
        "muse_library_fixer",
        [
            "storykit.py",
            "guikit.py",
            "error_handler.py",
            "log_utils.py",
            "tree_utils.py",
            "metakit.py",
        ],
        False,
    ),
    "MediaMatcher.zip": (
        "media",
        "media_matcher",
        [
            "storykit.py",
            "guikit.py",
            "error_handler.py",
            "log_utils.py",
            "tree_utils.py",
            "metakit.py",
        ],
        True,
    ),
    "InkbunnySoFurryDownloader.zip": (
        "furry",
        "inkbunny_sofurry_downloader",
        SHARED,
        False,
    ),
    "PluginPackManager.zip": (
        "pack_manager",
        "plugin_pack_manager",
        ["guikit.py", "error_handler.py"],
        False,
    ),
}
PLUGINS_BY_IMPORT = [v[1] for v in PLUGINS.values()]

# Companion metadata sources: zip name -> (source folder, import name, plugin folder, vendored FanFicFare?)
SOURCES = {
    "TakeoutGoogleBooksSource.zip": ("plugin_source", "takeout_google_books_source", "plugin", False),
    "EpubPromoScrubberSource.zip": ("scrubber_source", "epub_promo_scrubber_source", "scrubber_plugin", False),
    "MetabodsMetadataSource.zip": ("metabods_source", "metabods_metadata_source", "metabods", False),
    "NiftyMetadataSource.zip": ("nifty_source", "nifty_metadata_source", "nifty", False),
    "StoryCollectionTaggerSource.zip": ("tagger_source", "story_collection_tagger_source", "tagger", False),
    "FanficMetadataSource.zip": ("fanfic_source", "fanfic_metadata_source", "fanfic", True),
    "RedditMetadataSource.zip": ("reddit_source", "reddit_metadata_source", "reddit", False),
    "GeminiMetadataSource.zip": ("gemini_source", "gemini_metadata_source", "gemini", False),
    "ClaudeMetadataSource.zip": ("claude_source", "claude_metadata_source", "claude", False),
    "MediaMatcherMetadataSource.zip": ("media_source", "media_matcher_source", "media", False),
    "InkbunnySoFurryMetadataSource.zip": ("furry_source", "inkbunny_sofurry_metadata_source", "furry", False),
}
SOURCES_BY_IMPORT = [v[1] for v in SOURCES.values()]

# The plugin modules a metadata source needs: its metadata_source module plus the pure modules that module
# (transitively) imports. GUI modules (action.py, ui.py, ...) are left out — they import the plugin's own
# import name and Qt, neither of which a metadata source may touch.
SOURCE_FILES = {
    "plugin": ["metadata_source.py"],
    "scrubber_plugin": ["core.py", "profiles.py", "image_classifier.py", "metadata_source.py"],
    "metabods": ["core.py", "metadata_source.py"],
    "nifty": ["core.py", "metadata_source.py"],
    "tagger": ["rules.py", "fff_sites.py", "config.py", "metadata_source.py"],
    "fanfic": ["engine.py", "config.py", "metadata_source.py"],
    "reddit": ["core.py", "config.py", "metadata_source.py"],
    "gemini": ["engine.py", "providers.py", "config.py", "metadata_source.py"],
    "claude": ["engine.py", "providers.py", "config.py", "metadata_source.py"],
    "media": ["sources.py", "matching.py", "tags.py", "config.py", "metadata_source.py"],
    "furry": ["core.py", "config.py", "metadata_source.py"],
}

# Shared modules from common/ a metadata source needs (metakit.py is always added on top of these).
SOURCE_SHARED = {
    "plugin": ["storykit.py"],
    "scrubber_plugin": [],
    "metabods": ["storykit.py"],
    "nifty": ["storykit.py"],
    "tagger": [],
    "fanfic": [],
    "reddit": ["storykit.py"],
    "gemini": ["storykit.py"],
    "claude": ["storykit.py"],
    "media": [],
    "furry": ["storykit.py"],
}

# FanFicFare parts left out: the command line, and the txt/html/mobi writers (the txt writer needs the GPL-licensed
# html2text; this plugin only ever writes EPUB).
FFF_EXCLUDE = {
    "cli.py",
    "mobi.py",
    "mobihtml.py",
    "writers/writer_txt.py",
    "writers/writer_html.py",
    "writers/writer_mobi.py",
}
FFF_WRITERS_INIT = """# Replaced when bundled into the fanfic plugin: only the EPUB writer is shipped.
from ..exceptions import FailedToDownload

from .writer_epub import EpubWriter


def getWriter(type, config, story):
    if type == "epub":
        return EpubWriter(config, story)
    raise FailedToDownload("(%s) is not a supported download format." % type)
"""
THIRD_PARTY = [
    ("FanFicFare", "fanficfare"),
    ("cloudscraper", "cloudscraper"),
    ("requests", "requests"),
    ("urllib3", "urllib3"),
    ("certifi", "certifi"),
    ("idna", "idna"),
    ("charset-normalizer", "charset_normalizer"),
    ("requests-file", "requests_file"),
    ("requests-toolbelt", "requests_toolbelt"),
    ("pyparsing", "pyparsing"),
]
NOTICE = """The fanfic plugin bundles FanFicFare (https://github.com/JimmXinu/FanFicFare), licensed under the Apache License 2.0
(text below), by Jim Miller and contributors. Modifications for bundling: it is installed as a sub-package of this plugin;
absolute "from fanficfare..." imports were changed to relative imports; the command line (cli.py) and the txt, html and
mobi writers were removed and writers/__init__.py replaced so that only EPUB output is available.

cloudscraper has one change: user_agent/__init__.py reads browsers.json through pkgutil instead of open(), so it works from
inside a zip. requests, urllib3, certifi, idna, charset-normalizer, requests-file, requests-toolbelt, pyparsing and
brotlidecpy are bundled unmodified. The requests stack is bundled because current Calibre no longer provides
requests/urllib3 to plugins, and FanFicFare 4.63 imports urllib3 directly. All are under their own licenses, included below.
"""


def _package_files(package_dir):
    for path in sorted(package_dir.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            yield path


def _licenses():
    from importlib import metadata

    parts = [NOTICE]
    for dist_name, _ in THIRD_PARTY:
        try:
            dist = metadata.distribution(dist_name)
        except metadata.PackageNotFoundError:
            continue
        for f in dist.files or []:
            if re.search(r"(?i)(^|[/\\])(licen[cs]e|notice)[^/\\]*$", str(f)):
                try:
                    file_path = Path(dist.locate_file(f))
                    if hasattr(file_path, "is_file") and not file_path.is_file():
                        continue
                    parts.append(
                        f"\n===== {dist_name} {dist.version}: {getattr(f, 'name', str(f))} =====\n"
                        + file_path.read_text(encoding="utf-8", errors="replace")
                    )
                except Exception:
                    continue
    return "\n".join(parts)


CLOUDSCRAPER_OLD = "with open(os.path.join(os.path.dirname(__file__), 'browsers.json'), 'r') as fp:"
CLOUDSCRAPER_NEW = (
    "import io, pkgutil  # patched: read the data file through the import system so it works from a zip\n"
    "        with io.StringIO(pkgutil.get_data(__name__, 'browsers.json').decode('utf-8')) as fp:"
)


def _patch_cloudscraper(text):
    if CLOUDSCRAPER_OLD not in text:
        raise RuntimeError("cloudscraper changed: the browsers.json patch no longer applies")
    return text.replace(CLOUDSCRAPER_OLD, CLOUDSCRAPER_NEW)


def add_vendored(z):
    """Copy FanFicFare and its imported dependencies from the running environment into the zip."""
    try:
        import certifi
        import charset_normalizer
        import cloudscraper
        import fanficfare
        import idna
        import pyparsing
        import requests
        import requests_file
        import requests_toolbelt
        import urllib3
    except ImportError as exc:
        raise ImportError(f'{exc}; run "pip install fanficfare" in this Python to build the fanfic plugin') from exc
    fff_root = Path(fanficfare.__file__).parent
    for path in _package_files(fff_root):
        rel = path.relative_to(fff_root).as_posix()
        if rel in FFF_EXCLUDE:
            continue
        arcname = "fanficfare/" + rel
        if rel == "writers/__init__.py":
            z.writestr(arcname, FFF_WRITERS_INIT)
        elif path.suffix == ".py":
            depth = rel.count("/")
            dots = "." * (depth + 1)
            text = path.read_text(encoding="utf-8")
            text = re.sub(
                r"^(\s*)from fanficfare(?:\.([\w.]+))?\s+import\b",
                lambda m: f"{m.group(1)}from {dots}{m.group(2) or ''} import",
                text,
                flags=re.M,
            )
            if re.search(r"^\s*import fanficfare\b", text, re.M):
                raise RuntimeError(f"{rel} still imports fanficfare by its absolute name")
            z.writestr(arcname, text)
        else:
            z.write(path, arcname)
    for module in (
        cloudscraper,
        requests,
        urllib3,
        certifi,
        idna,
        charset_normalizer,
        requests_file,
        requests_toolbelt,
        pyparsing,
    ):
        base = Path(module.__file__).parent
        for path in _package_files(base):
            if path.suffix in (".so", ".pyd", ".dll"):
                continue  # native accelerators (e.g. charset-normalizer's) can't load from a zip; the pure-Python code works without them
            arcname = f"{base.name}/{path.relative_to(base).as_posix()}"
            if arcname == "cloudscraper/user_agent/__init__.py":
                z.writestr(arcname, _patch_cloudscraper(path.read_text(encoding="utf-8")))
            else:
                z.write(path, arcname)
    bro = root / "third_party" / "brotlidecpy"
    for path in _package_files(bro):
        if path.name == "LICENSE":
            continue
        z.write(path, f"brotlidecpy/{path.name}")
    z.write(
        root / "docs" / "royalroad-flaresolverr.md", "royalroad-flaresolverr.md"
    )  # shown by the plugin's setup dialog
    z.writestr(
        "THIRD_PARTY_LICENSES.txt",
        _licenses()
        + "\n===== brotlidecpy 1.0.3 (pure-Python Brotli decoder) =====\n"
        + (bro / "LICENSE").read_text(encoding="utf-8")
        + "\nSource: https://github.com/sidney/brotlidecpy\n",
    )


def add_mutagen(z):
    """Copy pure-Python mutagen from third_party/mutagen into the MediaMatcher zip."""
    mutagen_dir = root / "third_party" / "mutagen"
    if not mutagen_dir.exists():
        raise ImportError(f"{mutagen_dir} not found; vendored mutagen is required to build MediaMatcher")
    for path in _package_files(mutagen_dir):
        if path.name == "COPYING" or path.name == "LICENSE":
            continue
        rel = path.relative_to(mutagen_dir).as_posix()
        z.write(path, f"mutagen/{rel}")
    copying = mutagen_dir / "COPYING"
    if copying.exists():
        z.writestr("MUTAGEN_LICENSE.txt", copying.read_text(encoding="utf-8", errors="replace"))


def build_all(dest, skip_unavailable=False):
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    built = {}
    for zip_name, (folder, import_name, shared, vendored) in PLUGINS.items():
        target = dest / zip_name
        try:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
                for path in sorted((root / folder).rglob("*")):
                    if path.is_file() and "__pycache__" not in path.parts and path.suffix in (".py", ".json"):
                        arcname = path.relative_to(root / folder).as_posix()
                        z.write(path, arcname)
                for name in shared:
                    z.write(root / "common" / name, name)
                z.writestr(f"plugin-import-name-{import_name}.txt", "")
                if vendored:
                    if zip_name == "FanficDownloader.zip":
                        add_vendored(z)
                    elif zip_name == "MediaMatcher.zip":
                        add_mutagen(z)
        except ImportError as exc:
            target.unlink(missing_ok=True)
            if not skip_unavailable:
                raise
            print(f"Skipped {zip_name}: {exc}", file=sys.stderr)
            continue
        built[import_name] = target
    for zip_name, (source_folder, import_name, folder, vendored) in SOURCES.items():
        target = dest / zip_name
        try:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
                z.write(root / source_folder / "__init__.py", "__init__.py")
                for name in SOURCE_FILES[folder]:
                    z.write(root / folder / name, name)
                for name in dict.fromkeys([*SOURCE_SHARED[folder], "metakit.py"]):
                    z.write(root / "common" / name, name)
                z.writestr(f"plugin-import-name-{import_name}.txt", "")
                if vendored:
                    add_vendored(z)
        except ImportError as exc:
            target.unlink(missing_ok=True)
            if not skip_unavailable:
                raise
            print(f"Skipped {zip_name}: {exc}", file=sys.stderr)
            continue
        built[import_name] = target

    calibre_link_zip = root / "calibre_link" / "CalibreLink.zip"
    if calibre_link_zip.exists():
        import shutil

        target = dest / "CalibreLink.zip"
        shutil.copy2(calibre_link_zip, target)
        built["calibre_link"] = target
    elif (root / "calibre_link").exists():
        try:
            import subprocess

            subprocess.run(
                [sys.executable, str(root / "calibre_link" / "build_zip.py")],
                check=True,
                cwd=str(root / "calibre_link"),
            )
            if calibre_link_zip.exists():
                import shutil

                target = dest / "CalibreLink.zip"
                shutil.copy2(calibre_link_zip, target)
                built["calibre_link"] = target
        except Exception:
            pass

    return built


if __name__ == "__main__":
    skip_unavailable = "--skip-unavailable" in sys.argv and "--strict" not in sys.argv
    for target in build_all(root / "dist", skip_unavailable=skip_unavailable).values():
        print(target)
