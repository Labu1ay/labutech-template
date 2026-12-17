"""Re-insert DOTween.js into a freshly built Luna playable.

WHY THIS EXISTS
---------------
Luna ships `engine/unity/bin/DOTween.js` (1.24 MB, it defines DG.Tweening.DOTween)
inside every build, but only REFERENCES it from the generated `iframe.html` when the
build declares a "DOTween" requirement. In this project that requirement is never
emitted -- `js/package.json` comes out as {"requires":["Newtonsoft.Json"]} -- so the
script tag is omitted and the class is undefined at runtime.

The damage is total rather than cosmetic, because `PlayableCore.Init()` runs
`PlayablePluginsInitializer.Init()` (which calls DOTween.SetTweensCapacity) BEFORE it
builds the ServiceLocator. The exception aborts Init, the locator is never created, and
every frame afterwards throws on Tick/LateTick/FixedTick. The result is a black screen
with a working audio track.

Measured on the 2026-08-07 build: 57774 log lines and 551 null-Tick errors before,
245 lines and none after.

Patching manifest.json or js/package.json AFTER a build does nothing -- the script list
is baked into iframe.html at build time, so iframe.html is the only thing worth fixing
post-build.

USAGE
-----
    python Tools/luna-fix-dotween.py            # patch the newest build under LunaTemp
    python Tools/luna-fix-dotween.py --check    # report only, exit 1 if the tag is missing

Idempotent: running it twice is a no-op. Re-run after EVERY Luna build until the
pipeline emits the requirement on its own.
"""

import argparse
import io
import os
import sys

TAG = '<script src="engine\\unity\\bin\\DOTween.js" defer="defer" type="text/javascript"></script>'
ANCHOR = 'engine\\unity\\bin\\UnityEngine.UI.js'


def find_iframes(root):
    """Every built iframe.html under LunaTemp, newest first."""
    found = []
    stage4 = os.path.join(root, "LunaTemp", "stage4")

    for base, _dirs, files in os.walk(stage4):
        if "iframe.html" in files:
            path = os.path.join(base, "iframe.html")
            found.append((os.path.getmtime(path), path))

    found.sort(reverse=True)
    return [p for _mtime, p in found]


def patch(path, check_only):
    html = io.open(path, encoding="utf-8", errors="replace").read()

    if "DOTween.js" in html:
        print("  ok      DOTween.js already referenced -- %s" % path)
        return True

    if check_only:
        print("  MISSING DOTween.js is not referenced -- %s" % path)
        return False

    index = html.find(ANCHOR)

    if index < 0:
        print("  FAILED  anchor %s not found -- %s" % (ANCHOR, path))
        return False

    # Clone the UnityEngine.UI.js tag so the attributes (defer, type) match whatever
    # this pipeline version emits, then swap the filename. Placed immediately after it,
    # which is where Bridge's own harness (engine/unity/bin/index.html) puts DOTween.
    start = html.rfind("<script", 0, index)
    end = html.find("</script>", index) + len("</script>")
    tag = html[start:end].replace("UnityEngine.UI.js", "DOTween.js")

    io.open(path + ".bak", "w", encoding="utf-8").write(html)
    io.open(path, "w", encoding="utf-8").write(html[:end] + tag + html[end:])

    print("  patched inserted %s -- %s" % (tag, path))
    return True


CONFIG_KEY = '"externalJSLibraries"'
CONFIG_ENTRY = "./Assets/DOTween.js"


def config(project, check_only):
    """Ensure luna.json ships DOTween.js as an external JS library.

    This is the half that reaches a playground/cloud build. The iframe patch above only
    ever touches a local artefact, and stage4 writes and uploads in one breath.

    Textual, not parsed: luna.json is 1.5 MB of generated config and a serializer
    round-trip would rewrite all of it. Kept byte-identical to the same edit in
    Assets/Scripts/Editor/LunaBuildDOTweenFixer.cs.
    """
    path = os.path.join(project, "luna.json")

    if not os.path.exists(path):
        print("  MISSING no luna.json at %s" % path)
        return False

    if not os.path.exists(os.path.join(project, "Assets", "DOTween.js")):
        print("  FAILED  Assets/DOTween.js is absent -- copy the pristine 1135568 B bin/DOTween.js "
              "from CommonPackages/Playworks/<version>/pipeline/templates/LunaCompiler")
        return False

    text = io.open(path, encoding="utf-8").read()
    key = text.find(CONFIG_KEY)

    if key < 0:
        print("  FAILED  %s not found in luna.json -- the config changed shape" % CONFIG_KEY)
        return False

    open_at = text.find("[", key)
    close_at = text.find("]", open_at) if open_at >= 0 else -1

    if open_at < 0 or close_at < 0:
        print("  FAILED  %s in luna.json is not a list" % CONFIG_KEY)
        return False

    body = text[open_at + 1:close_at]

    if "DOTween.js" in body:
        print("  ok      luna.json lists %s" % CONFIG_ENTRY)
        return True

    if check_only:
        print("  MISSING luna.json does not list %s -- the next build ships a black screen" % CONFIG_ENTRY)
        return False

    if body.strip():
        inserted = '\n                "%s",' % CONFIG_ENTRY + body
    else:
        inserted = '\n                "%s"\n            ' % CONFIG_ENTRY

    io.open(path + ".bak", "w", encoding="utf-8").write(text)
    io.open(path, "w", encoding="utf-8", newline="").write(
        text[:open_at + 1] + inserted + text[close_at:])

    print("  patched luna.json now lists %s" % CONFIG_ENTRY)
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=os.getcwd(), help="repo root (default: cwd)")
    parser.add_argument("--check", action="store_true", help="report only, do not write")
    args = parser.parse_args()

    # The config first: it is the half that decides what the UPLOADED build contains, and it
    # is checkable without a build having happened at all.
    ok = config(args.project, args.check)

    iframes = find_iframes(args.project)

    if not iframes:
        print("no built iframe.html under LunaTemp/stage4 -- nothing local to patch")
        return 0 if ok else 1

    for path in iframes:
        ok = patch(path, args.check) and ok

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
