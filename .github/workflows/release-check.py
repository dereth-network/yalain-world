"""What release.yml checks and writes, in one place it can be tried without a run.

A release is one archive, `yalain-world-<tag>.zip`, its `.sha256`, and `manifest.json` (format 2), which names
the world's one layer, `base`: its digest (what it is made of, the same whatever builds it), its version, and
its pack, the archive, with the oldest Yalain that serves it.

release-check.py pin
    Reads release.toml's builder, and the tag: it names the version, `v<x.y.z>`, and its message holds the
    lines `manifest.json sha256 <hex>`, the manifest the release must make, and `min_yalain <version>`, the
    oldest Yalain that serves it; and `fix: <why>` when the release is a fix. A run without a tag (by hand)
    is a dry run of the next version. Refuses an unset pin, a tag that isn't a version, and a tag without
    those lines. Writes what it read to GITHUB_OUTPUT when set, else prints it.

release-check.py before <tag> <manifest.json to write>
    For a newest release made before releases carried a manifest: its manifest as the rule reads it, worked
    out from its tag's files (its digest, its version, its format_version). It names no pack.

release-check.py plan <previous manifest.json, or -> [--fix] [--tag <tag>]
    The version the rule gives this tree after the previous release; refuses a tag that isn't it, and a
    tree in which nothing changed. Writes `tag`, `version` and `since` to GITHUB_OUTPUT when set, else
    prints them.

release-check.py manifest <release folder> <previous manifest.json, or -> <tag> [<min_yalain>] [--fix]
    Writes manifest.json into the release folder: this tree's digest, the version the rule gives it (which
    must be the tag's), and the archive the folder holds as the layer's pack, with `min_yalain` (a dry run
    without one keeps the previous release's).

release-check.py verify <builder checkout> <release folder> <what rustc -V said> [<manifest sha256>]
    Refuses unless the builder, its Cargo.lock and the compiler are the ones release.toml pins; the
    manifest is the one the tag states (when one is given), of this world, built by the builder; and the
    folder holds the archive the manifest names, with its hash and size, its `.sha256`, the notes and
    the manifest, and nothing else.

release-check.py versions <previous manifest.json, or -> <manifest.json> [--fix]
    Refuses a release whose version isn't the rule's after the previous, a pack the previous release held
    that changed but whose pack.toml's version isn't higher than the one it was released with, and a
    world.lock that dropped or renumbered a symbol the previous release's held.

The version rule: the first release is 0.1.0; the world's format_version grew: the major number; any
other change to a value in the world's files (world.toml, world.lock, the packs' .toml files; a comment or
the layout alone changes nothing): the minor number, or the patch number for a release made as a fix;
nothing changed: no release.
"""
import datetime, hashlib, io, json, os, re, struct, subprocess, sys, tarfile, tempfile, tomllib
from pathlib import Path

VERSION = re.compile(r"v(\d+)\.(\d+)\.(\d+)")
MANIFEST_LINE = re.compile(r"^manifest\.json sha256 ([0-9a-f]{64})$", re.M)
MIN_YALAIN_LINE = re.compile(r"^min_yalain (\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?)$", re.M)
FIX_LINE = re.compile(r"^fix: \S.*$", re.M)
LAYER = "dereth-world-layer 1"
BASE_FILES = ("world.lock", "FEATURES.toml")
# A pack's folders that hold a world builder's own files, not the world's.
BUILDER_FOLDERS = ("records", "edits", "art")


def refuse(why):
    print(f"::error::{why}")
    sys.exit(1)


def read_toml(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def pins():
    return read_toml("release.toml")


def world_toml(root="."):
    return read_toml(Path(root) / "world.toml")


def output(values):
    text = "".join(f"{k}={v}\n" for k, v in values.items())
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(text)
    else:
        print(text, end="")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def numbers(version):
    m = VERSION.fullmatch(f"v{version}")
    return tuple(int(x) for x in m.groups()) if m else None


def zip_name(tag):
    return f"yalain-world-{tag}.zip"


def notes_name(tag):
    return f"yalain-world-{tag}.notes.md"


# --- The tag ------------------------------------------------------------------------------------------------------


def tag_message(tag):
    """The tag's message; empty for a tag that has none (one that isn't annotated)."""
    done = subprocess.run(
        ["git", "for-each-ref", f"refs/tags/{tag}", "--format=%(objecttype)%0a%(contents)"],
        capture_output=True, text=True,
    )
    kind, _, message = done.stdout.partition("\n")
    return message if kind.strip() == "tag" else ""


def tag_facts(message):
    """What a tag's message states: (manifest sha256 or None, min_yalain or None, whether it is a fix)."""
    sha, least = MANIFEST_LINE.search(message), MIN_YALAIN_LINE.search(message)
    return (sha.group(1) if sha else None, least.group(1) if least else None, bool(FIX_LINE.search(message)))


def pin():
    builder = pins().get("builder", {})
    for name in ("commit", "cargo_lock_sha256", "toolchain"):
        if not builder.get(name):
            refuse(f"release.toml doesn't set builder.{name}")
    if os.environ.get("GITHUB_REF_TYPE") == "tag":
        tag = os.environ["GITHUB_REF_NAME"]
        if not VERSION.fullmatch(tag):
            refuse(f"the tag {tag} isn't a version, v<major>.<minor>.<patch>")
        manifest, least, fix = tag_facts(tag_message(tag))
        if not manifest:
            refuse(f"the tag {tag} has no line `manifest.json sha256 <hex>`: make it with the release script")
        if not least:
            refuse(f"the tag {tag} has no line `min_yalain <version>`: make it with the release script")
        version = tag[1:]
    else:
        tag, version, manifest, least, fix = "", "next", "", "", False
    output({
        "tag": tag,
        "version": version,
        "manifest": manifest,
        "min_yalain": least,
        "fix": "true" if fix else "false",
        "commit": builder["commit"],
        "toolchain": builder["toolchain"].split()[1],
    })


# --- The digest (Dereth's docs/formats/51-world-release.md, section 3: the base layer) -------------------------------


def canonical(v):
    """A TOML value as canonical JSON."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return '{"float":"' + struct.pack(">d", v).hex() + '"}'
    if isinstance(v, str):
        return json_string(v)
    if isinstance(v, list):
        return "[" + ",".join(canonical(x) for x in v) + "]"
    if isinstance(v, dict):
        keys = sorted(v, key=lambda k: k.encode("utf-8"))
        return "{" + ",".join(json_string(k) + ":" + canonical(v[k]) for k in keys) + "}"
    if isinstance(v, (datetime.datetime, datetime.date, datetime.time)):
        return '{"datetime":' + json_string(datetime_text(v)) + "}"
    refuse(f"a value canonical JSON has no form for ({v!r})")


def datetime_text(v):
    def clock(t):
        text = f"{t.hour:02}:{t.minute:02}:{t.second:02}"
        return text + (("." + f"{t.microsecond:06}".rstrip("0")) if t.microsecond else "")
    if isinstance(v, datetime.datetime):
        text = f"{v.year:04}-{v.month:02}-{v.day:02}T{clock(v)}"
        off = v.utcoffset()
        if off is None:
            return text
        minutes = int(off.total_seconds()) // 60
        if minutes == 0:
            return text + "Z"
        sign, m = ("-", -minutes) if minutes < 0 else ("+", minutes)
        return text + f"{sign}{m // 60:02}:{m % 60:02}"
    if isinstance(v, datetime.date):
        return f"{v.year:04}-{v.month:02}-{v.day:02}"
    return clock(v)


ESCAPES = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\f": "\\f", "\n": "\\n", "\r": "\\r", "\t": "\\t"}


def json_string(s):
    return '"' + "".join(ESCAPES.get(c) or (f"\\u{ord(c):04x}" if ord(c) < 0x20 else c) for c in s) + '"'


def file_sha(path):
    """A TOML file by its parsed values as canonical JSON; any other by its bytes, CR LF read as LF."""
    path = Path(path)
    data = path.read_bytes()
    if path.suffix == ".toml" or path.name == "world.lock":
        try:
            values = tomllib.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
            refuse(f"{path} doesn't read as TOML ({e})")
        return hashlib.sha256(canonical(values).encode("utf-8")).hexdigest()
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def pack_files(pack):
    """Every .toml file under a pack's folder but its world builder's folders, by path from it."""
    pack, out = Path(pack), []
    for top, dirs, files in os.walk(pack):
        if Path(top) == pack:
            dirs[:] = [d for d in dirs if d not in BUILDER_FOLDERS]
        out += [Path(top, n).relative_to(pack).as_posix() for n in files if n.endswith(".toml")]
    return sorted(out, key=lambda p: p.encode("utf-8"))


def digest(root="."):
    """The world's one layer's digest: world.toml as canonical JSON, then world.lock and each pack's .toml files,
    in load order, each by its parsed values."""
    root = Path(root)
    world = world_toml(root)
    if "lineage" in world or "land" in world:
        refuse("world.toml names a lineage or a land: a world released as one archive has neither")
    lines = [LAYER, "layer base", "world " + canonical(world)]
    for name in BASE_FILES:
        if (root / name).is_file():
            lines.append(f"file {name} {file_sha(root / name)}")
    for p in world.get("packs", []):
        for r in pack_files(root / p):
            lines.append(f"file {p}/{r} {file_sha(root / p / r)}")
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


# --- The version ----------------------------------------------------------------------------------------------------


def version_of(m):
    return m.get("version") or m["release"].removeprefix("v")


def base_layer(m):
    return next((l for l in m.get("layers", []) if l.get("id") == "base"), {})


def next_version(previous, fmt, now_digest, fix=False):
    """The version the rule gives a release of `now_digest` after `previous` (None: the first), and why; (None,
    why) when nothing changed."""
    if previous is None:
        return "0.1.0", "the first release"
    was = numbers(version_of(previous))
    if was is None:
        refuse(f"{previous['release']} isn't a version")
    a, b, c = was
    pf = previous.get("format_version") or 1
    if fmt < pf:
        refuse(f"the world's format_version went back from {pf} to {fmt}")
    if fmt > pf:
        return f"{a + 1}.0.0", f"major: format_version {pf} to {fmt}"
    if base_layer(previous).get("digest") == now_digest:
        return None, "nothing changed"
    if fix:
        return f"{a}.{b}.{c + 1}", "patch: a fix"
    return f"{a}.{b + 1}.0", "minor: the world's content changed"


def read_previous(path):
    return None if path == "-" else json.loads(Path(path).read_text(encoding="utf-8"))


def plan(previous_path, fix=False, tag=""):
    previous = read_previous(previous_path)
    want, why = next_version(previous, world_toml().get("format_version") or 1, digest(), fix)
    if want is None:
        refuse(f"nothing changed since {previous['release']}, so there is nothing to release")
    if tag and tag != f"v{want}":
        refuse(f"the tag {tag} should be v{want} ({why}), by the version rule")
    print(f"v{want}: {why}", file=sys.stderr)
    output({"tag": f"v{want}", "version": want, "since": previous["release"] if previous else ""})


def before(tag, out):
    """The manifest the rule reads of the release `tag`, from its tag's files, for a release made before releases
    carried one."""
    if not VERSION.fullmatch(tag):
        refuse(f"{tag} isn't a version")
    tar = subprocess.run(["git", "archive", tag], capture_output=True)
    if tar.returncode != 0:
        refuse(f"git archive {tag}: {tar.stderr.decode(errors='replace').strip()}")
    with tempfile.TemporaryDirectory(prefix="release-before-") as t:
        with tarfile.open(fileobj=io.BytesIO(tar.stdout)) as tf:
            tf.extractall(t, filter="data")
        world = world_toml(t)
        release_toml = Path(t) / "release.toml"
        builder = (read_toml(release_toml).get("builder") or {}).get("commit") if release_toml.is_file() else None
        m = {
            "format": 2,
            "world": world["key"],
            "release": tag,
            "version": tag[1:],
            "previous": None,
            "format_version": world.get("format_version") or 1,
            "builder": builder,
            "land": None,
            "layers": [{"id": "base", "dataset_id": "", "era": world.get("era", ""), "written": True,
                        "digest": digest(t), "version": tag[1:], "pack": None}],
        }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(dumps(m), encoding="utf-8")
    print(f"{tag}: published before releases carried a manifest; its digest worked out from its tag")


# --- The manifest ---------------------------------------------------------------------------------------------------


def dumps(m):
    return json.dumps(m, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def manifest_for(previous, tag, archive, min_yalain, commit, fix=False, root="."):
    """This tree's manifest, its one layer's pack the archive at `archive`."""
    world = world_toml(root)
    fmt = world.get("format_version") or 1
    d = digest(root)
    want, why = next_version(previous, fmt, d, fix)
    if want is None:
        refuse(f"nothing changed since {previous['release']}, so there is nothing to release")
    if tag != f"v{want}":
        refuse(f"the tag {tag} should be v{want} ({why}), by the version rule")
    sha = sha256_of(archive)
    pack = {"release": tag, "asset": zip_name(tag), "sha256": sha, "size": Path(archive).stat().st_size}
    if min_yalain:
        pack["min_yalain"] = min_yalain
    return {
        "format": 2,
        "world": world["key"],
        "release": tag,
        "version": want,
        "previous": previous["release"] if previous else None,
        "format_version": fmt,
        "builder": commit,
        "land": None,
        "layers": [{"id": "base", "dataset_id": sha[:32], "era": world.get("era", ""), "written": True,
                    "digest": d, "version": want, "pack": pack}],
    }


def write_manifest(release, previous_path, tag, min_yalain="", fix=False):
    """Without `min_yalain` (a dry run: a tag always names one), the release before's."""
    previous = read_previous(previous_path)
    min_yalain = min_yalain or ((base_layer(previous or {}).get("pack") or {}).get("min_yalain") or "")
    if min_yalain and not MIN_YALAIN_LINE.fullmatch(f"min_yalain {min_yalain}"):
        refuse(f"{min_yalain!r} isn't a Yalain version")
    archive = Path(release) / zip_name(tag)
    if not archive.is_file():
        refuse(f"{archive} wasn't made")
    m = manifest_for(previous, tag, archive, min_yalain, pins()["builder"]["commit"], fix)
    (Path(release) / "manifest.json").write_text(dumps(m), encoding="utf-8")
    print(f"{tag}: manifest.json written")


def verify(builder, release, rustc_said, manifest_sha=""):
    pinned, builder, release = pins()["builder"], Path(builder), Path(release)
    head = subprocess.run(
        ["git", "-C", str(builder), "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()
    if head != pinned["commit"]:
        refuse(f"the builder is at {head}, release.toml pins {pinned['commit']}")
    lock = hashlib.sha256((builder / "Cargo.lock").read_bytes()).hexdigest()
    if lock != pinned["cargo_lock_sha256"]:
        refuse(f"the builder's Cargo.lock is {lock}, release.toml pins {pinned['cargo_lock_sha256']}")
    if rustc_said.strip() != pinned["toolchain"]:
        refuse(f"built with {rustc_said.strip()}, release.toml pins {pinned['toolchain']}")

    path = release / "manifest.json"
    if not path.is_file():
        refuse("no manifest.json was made")
    found = sha256_of(path)
    if manifest_sha and found != manifest_sha:
        refuse(f"the manifest is {found}, the tag states {manifest_sha}: nothing published")
    m = json.loads(path.read_text(encoding="utf-8"))
    if m["world"] != world_toml()["key"]:
        refuse(f"the manifest is of {m['world']}, not {world_toml()['key']}")
    if m.get("builder") != pinned["commit"]:
        refuse(f"the manifest says it was built by {m.get('builder')}, release.toml pins {pinned['commit']}")
    tag, pack = m["release"], base_layer(m).get("pack") or {}
    archive = release / zip_name(tag)
    if pack.get("asset") != zip_name(tag) or pack.get("release") != tag or not archive.is_file():
        refuse(f"the manifest doesn't name this release's archive {zip_name(tag)}")
    sha = sha256_of(archive)
    if pack.get("sha256") != sha or pack.get("size") != archive.stat().st_size:
        refuse(f"{archive.name} isn't the archive the manifest hashes")
    side = release / f"{zip_name(tag)}.sha256"
    if not side.is_file() or side.read_text(encoding="utf-8").split()[:1] != [sha]:
        refuse(f"{side.name} doesn't state the archive's SHA-256")
    files = {p.name for p in release.iterdir() if p.is_file()}
    expected = {zip_name(tag), side.name, notes_name(tag), "manifest.json"}
    if files != expected:
        refuse(f"the release folder holds {sorted(files)}, a release is {sorted(expected)}")
    print(f"{tag}: manifest {found}" + (", as the tag states" if manifest_sha else " (a dry run: no tag)")
          + f"; archive {sha}" + (f"; Yalain {pack['min_yalain']} or newer" if pack.get("min_yalain") else ""))


# --- What a release may not do ---------------------------------------------------------------------------------------


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True)
    if done.returncode != 0:
        refuse(f"git {' '.join(args)}: {done.stderr.decode(errors='replace').strip()}")
    return done.stdout


def shown(ref, path):
    """A file's text at `ref`, or None when it has none."""
    done = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True)
    return done.stdout.decode("utf-8") if done.returncode == 0 else None


def pack_toml(ref, pack):
    return shown(ref, f"{pack}/pack.toml")


def version_numbers(version):
    """A version's whole numbers, to compare; None when it isn't a dotted run of whole numbers."""
    try:
        return tuple(int(part) for part in str(version).split("."))
    except ValueError:
        return None


def unmoved(previous, head="HEAD"):
    """The packs released at `previous` that changed by `head` without raising their version:
    [(pack, version then, version now)]."""
    released = sorted(
        path[: -len("/pack.toml")]
        for path in git("ls-tree", "-r", "-z", "--name-only", previous).decode("utf-8").split("\0")
        if path.count("/") == 1 and path.endswith("/pack.toml")
    )
    # A file moved between packs changes both.
    changed = {
        path.split("/", 1)[0]
        for path in git("diff", "--no-renames", "-z", "--name-only", previous, head).decode("utf-8").split("\0")
        if "/" in path
    }
    out = []
    for pack in released:
        after = pack_toml(head, pack) if pack in changed else None
        if after is None:
            continue
        then = tomllib.loads(pack_toml(previous, pack)).get("version")
        now = tomllib.loads(after).get("version")
        was, is_ = version_numbers(then), version_numbers(now)
        if was is None or is_ is None or is_ <= was:
            out.append((pack, then, now))
    return out


def lock_ids(text, where):
    """A world.lock's ids by kind and symbol; empty for none."""
    try:
        t = tomllib.loads(text) if text is not None else {}
    except tomllib.TOMLDecodeError as e:
        refuse(f"world.lock at {where} doesn't read as TOML ({e})")
    return {kind: dict(symbols) for kind, symbols in t.items() if isinstance(symbols, dict)}


def lock_faults(was, now):
    """What the lock `now` took from the lock `was`: a symbol dropped, a symbol given another id, or an id a symbol
    held given to another symbol of its kind. Empty when it only grew."""
    out = []
    for kind, symbols in sorted(was.items()):
        kept = now.get(kind, {})
        holders = {}
        for symbol, n in kept.items():
            holders.setdefault(n, []).append(symbol)
        for symbol, n in sorted(symbols.items()):
            if symbol not in kept:
                out.append(f"world.lock dropped [{kind}] {symbol!r} (id {n})")
            elif kept[symbol] != n:
                out.append(f"world.lock renumbered [{kind}] {symbol!r} from {n} to {kept[symbol]}")
            for other in sorted(holders.get(n, [])):
                if other != symbol:
                    out.append(f"world.lock gave [{kind}] {other!r} the id {n} that {symbol!r} held")
    return out


def lock_grew(previous, head="HEAD"):
    return lock_faults(lock_ids(shown(previous, "world.lock"), previous), lock_ids(shown(head, "world.lock"), head))


def version_faults(previous, now, fix=False):
    """What is wrong with the numbers of release `now` after `previous`: empty when nothing is."""
    out = []
    layer = base_layer(now)
    want, why = next_version(previous, now.get("format_version") or 1, layer.get("digest"), fix)
    if want is None:
        out.append(f"nothing changed since {previous['release']}, so there is nothing to release")
    elif want != version_of(now) or now["release"] != f"v{want}":
        out.append(f"{now['release']} should be v{want} ({why}), by the version rule")
    if layer.get("version") != version_of(now):
        out.append(f"base: its version {layer.get('version')} isn't the release's, though its digest changed")
    return out


def versions(previous_path, manifest_path, fix=False):
    previous = read_previous(previous_path)
    now = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    faults = version_faults(previous, now, fix)
    if previous is not None:
        for pack, then, n in unmoved(previous["release"]):
            faults.append(f"{pack} changed since {previous['release']} but its version {n} isn't higher than "
                          f"the released {then}: raise it in {pack}/pack.toml")
        faults += lock_grew(previous["release"])
    for f in faults:
        print(f"::error::{f}")
    if faults:
        sys.exit(1)
    print(f"{now['release']} is numbered by the rule, every pack that changed raised its version, and world.lock "
          "only grew")


if __name__ == "__main__":
    args = sys.argv[1:]
    fix = "--fix" in args
    args = [a for a in args if a != "--fix"]
    tag = ""
    if "--tag" in args:
        i = args.index("--tag")
        tag = args[i + 1] if i + 1 < len(args) else ""
        del args[i:i + 2]
    if args == ["pin"]:
        pin()
    elif args[:1] == ["before"] and len(args) == 3:
        before(*args[1:])
    elif args[:1] == ["plan"] and len(args) == 2:
        plan(args[1], fix, tag)
    elif args[:1] == ["manifest"] and len(args) in (4, 5):
        write_manifest(*args[1:], fix=fix)
    elif args[:1] == ["verify"] and len(args) in (4, 5):
        verify(*args[1:])
    elif args[:1] == ["versions"] and len(args) == 3:
        versions(*args[1:], fix=fix)
    else:
        sys.exit(__doc__)
