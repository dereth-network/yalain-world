"""Tests of release-check.py: the digest, the version rule, the tag's lines, the manifest, the release folder, a
changed pack's version and world.lock only growing.

    python3 -B -m unittest discover -s .github/workflows
"""
import contextlib, hashlib, importlib.util, io, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("release_check", HERE / "release-check.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)

PACK = 'format_version = 1\nname = "{name}"\nversion = "{version}"\ngame = "ac2"\nlicense = "CC0-1.0"\n'
WORLD = ('format_version = 1\nkey = "test-world"\ngame = "ac2"\nera = "eor"\n'
         'packs = ["camps", "quests", "loot"]\n')
BUILDER = "b5a5da6ab286bd63f8c2d16d7c05a9ccbb7da591"
RELEASE_TOML = (f'[builder]\nurl = "https://github.com/dereth-network/dereth"\ncommit = "{BUILDER}"\n'
                f'cargo_lock_sha256 = "{"1" * 64}"\ntoolchain = "rustc 1.98.1 (48a229cea 2026-09-01)"\n')


class World(unittest.TestCase):
    """A world repository of three packs, released as v0.1.0."""

    def setUp(self):
        self.was = os.getcwd()
        self.root = Path(tempfile.mkdtemp(prefix="release-check-"))
        os.chdir(self.root)
        self.env = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for k in ("GITHUB_OUTPUT", "GITHUB_REF_TYPE", "GITHUB_REF_NAME"):
            self.env.pop(k, None)
        self.git("init", "-q", "-b", "main")
        self.write("release.toml", RELEASE_TOML)
        self.write("world.toml", WORLD)
        self.write("world.lock", "# ids\n")
        self.write("README.md", "# A world\n")
        for name in ("camps", "quests", "loot"):
            self.pack(name, "0.1.0")
            self.write(f"{name}/server/rows.toml", f'[[row]]\nkey = "{name}-1"\nn = 1\n')
        self.commit()
        self.git("tag", "-a", "v0.1.0", "-m", "v0.1.0")

    def tearDown(self):
        os.chdir(self.was)
        shutil.rmtree(self.root, ignore_errors=True)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def write(self, path, text):
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text)

    def pack(self, name, version):
        self.write(f"{name}/pack.toml", PACK.format(name=name, version=version))

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", "change")

    def script(self, *args, env=None):
        return subprocess.run([sys.executable, "-B", str(HERE / "release-check.py"), *args], cwd=self.root,
                              env={**self.env, **(env or {})}, capture_output=True, text=True)

    def quiet(self, fn, *args, **kw):
        """Run a function that refuses by exiting; its output kept from the test's."""
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return fn(*args, **kw)

    def scratch(self, name):
        """A path beside the world, removed after the test."""
        path = self.root.parent / f"{self.root.name}-{name}"
        self.addCleanup(lambda: shutil.rmtree(path, True) if path.is_dir() else path.unlink(missing_ok=True))
        return path

    def previous(self):
        """v0.1.0's manifest, as the rule reads it."""
        out = self.scratch("before.json")
        self.quiet(rc.before, "v0.1.0", str(out))
        return json.loads(out.read_text())


class Digest(World):
    def test_comments_layout_key_order_and_how_a_value_is_written_change_nothing(self):
        was = rc.digest()
        self.write("camps/server/rows.toml", '# the camps\n[[row]]\nn   = 0x1\n"key" = \'camps-1\'\n')
        self.write("world.lock", "# other words\n\n")
        self.write("world.toml", "# a comment\n" + WORLD.replace('key = "test-world"\n', "")
                   + 'key = "test-world"\n')
        self.assertEqual(rc.digest(), was)

    def test_a_value_changed_in_a_pack_the_lock_or_the_world_moves_it(self):
        was = rc.digest()
        for path, text in (("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n'),
                           ("loot/server/more.toml", '[[row]]\nkey = "loot-2"\n'),
                           ("world.lock", '[wcid]\n"test:one" = 100000\n'),
                           ("world.toml", WORLD + '\n[[override]]\npack = "loot"\nover = "camps"\n')):
            with self.subTest(path=path):
                self.write(path, text)
                self.assertNotEqual(rc.digest(), was)
                was = rc.digest()

    def test_files_the_world_doesn_t_read_change_nothing(self):
        was = rc.digest()
        self.write("README.md", "# Another\n")
        self.write("CHANGES.md", "## v0.2.0\n- x\n")
        self.write("unlisted/pack.toml", PACK.format(name="unlisted", version="0.1.0"))
        self.write("camps/notes.txt", "not a toml file\n")
        self.write("camps/art/look.toml", "x = 1\n")
        self.assertEqual(rc.digest(), was)

    def test_the_load_order_moves_it(self):
        was = rc.digest()
        self.write("world.toml", WORLD.replace('["camps", "quests", "loot"]', '["quests", "camps", "loot"]'))
        self.assertNotEqual(rc.digest(), was)

    def test_a_world_with_a_lineage_or_a_land_is_refused(self):
        for extra in ('lineage = ["2000-01-first"]\n', '[land]\nconverter = "x"\n'):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                self.write("world.toml", WORLD + extra)
                self.quiet(rc.digest)

    def test_the_digest_is_the_layer_text_of_the_definition(self):
        self.write("world.toml", 'key = "w"\npacks = ["p"]\n')
        self.write("world.lock", "")
        self.write("p/pack.toml", 'name = "p"\n')
        sha = lambda text: hashlib.sha256(text.encode()).hexdigest()
        text = ("dereth-world-layer 1\nlayer base\n"
                'world {"key":"w","packs":["p"]}\n'
                f"file world.lock {sha('{}')}\n"
                f"file p/pack.toml {sha('{\"name\":\"p\"}')}\n")
        self.assertEqual(rc.digest(), sha(text))


class Rule(World):
    def test_a_change_is_a_minor_release_and_a_fix_a_patch(self):
        prev = self.previous()
        self.write("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n')
        d = rc.digest()
        self.assertEqual(rc.next_version(prev, 1, d), ("0.2.0", "minor: the world's content changed"))
        self.assertEqual(rc.next_version(prev, 1, d, fix=True), ("0.1.1", "patch: a fix"))

    def test_a_new_pack_is_a_minor_release_too(self):
        prev = self.previous()
        self.write("wilds/pack.toml", PACK.format(name="wilds", version="0.1.0"))
        self.write("world.toml", WORLD.replace('"loot"]', '"loot", "wilds"]'))
        self.assertEqual(rc.next_version(prev, 1, rc.digest())[0], "0.2.0")

    def test_nothing_changed_is_no_release_even_as_a_fix(self):
        prev = self.previous()
        self.write("README.md", "# Another\n")
        self.assertEqual(rc.next_version(prev, 1, rc.digest()), (None, "nothing changed"))
        self.assertEqual(rc.next_version(prev, 1, rc.digest(), fix=True)[0], None)

    def test_a_grown_format_version_is_a_major_release_and_a_lowered_one_is_refused(self):
        prev = self.previous()
        self.assertEqual(rc.next_version(prev, 2, "x", fix=True)[0], "1.0.0")
        prev["format_version"] = 2
        with self.assertRaises(SystemExit):
            self.quiet(rc.next_version, prev, 1, "x")

    def test_the_first_release_is_0_1_0(self):
        self.assertEqual(rc.next_version(None, 1, "x")[0], "0.1.0")

    def test_numbers_compare_as_numbers(self):
        prev = self.previous()
        prev["release"], prev["version"] = "v0.9.0", "0.9.0"
        self.assertEqual(rc.next_version(prev, 1, "x")[0], "0.10.0")

    def test_plan_refuses_a_tag_that_isn_t_the_rule_s_and_a_tree_that_didn_t_change(self):
        out = self.scratch("prev.json")
        out.write_text(json.dumps(self.previous()))
        run = self.script("plan", str(out))
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn("nothing changed since v0.1.0", run.stdout)
        self.write("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n')
        run = self.script("plan", str(out), "--tag", "")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(run.stdout, "tag=v0.2.0\nversion=0.2.0\nsince=v0.1.0\n")
        run = self.script("plan", str(out), "--tag", "v0.1.1")
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn("the tag v0.1.1 should be v0.2.0", run.stdout)
        run = self.script("plan", str(out), "--tag", "v0.1.1", "--fix")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)


class Tag(World):
    SHA = "ab" * 32

    def tag(self, *lines):
        self.git("tag", "-a", "v0.2.0", *[x for line in lines for x in ("-m", line)])
        return self.script("pin", env={"GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "v0.2.0"})

    def test_the_tag_names_the_manifest_the_oldest_yalain_and_a_fix(self):
        run = self.tag("v0.2.0", f"manifest.json sha256 {self.SHA}", "min_yalain 0.9.0", "fix: a quest pays again")
        self.assertEqual(run.returncode, 0, run.stdout)
        self.assertEqual(run.stdout, f"tag=v0.2.0\nversion=0.2.0\nmanifest={self.SHA}\nmin_yalain=0.9.0\n"
                                     f"fix=true\ncommit={BUILDER}\ntoolchain=1.98.1\n")

    def test_a_tag_without_a_fix_line_is_a_content_release(self):
        run = self.tag("v0.2.0", f"manifest.json sha256 {self.SHA}", "min_yalain 0.10.0-rc.1")
        self.assertIn("min_yalain=0.10.0-rc.1\nfix=false\n", run.stdout)
        self.assertEqual(rc.tag_facts("fix:\nfixes"), (None, None, False))

    def test_a_tag_without_the_manifest_or_the_oldest_yalain_is_refused(self):
        run = self.tag("v0.2.0", "min_yalain 0.9.0")
        self.assertEqual(run.returncode, 1)
        self.assertIn("no line `manifest.json sha256", run.stdout)
        self.git("tag", "-d", "v0.2.0")
        run = self.tag("v0.2.0", f"manifest.json sha256 {self.SHA}", "min_yalain 0.9")
        self.assertEqual(run.returncode, 1)
        self.assertIn("no line `min_yalain", run.stdout)

    def test_a_run_without_a_tag_is_a_dry_run(self):
        run = self.script("pin")
        self.assertEqual(run.stdout.splitlines()[:5], ["tag=", "version=next", "manifest=", "min_yalain=", "fix=false"])


class Manifest(World):
    def release(self, tag="v0.2.0", fix=False, min_yalain="0.9.0"):
        """The release folder of `tag` as the builder leaves it, with the manifest written."""
        folder = self.scratch("release")
        folder.mkdir(exist_ok=True)
        (folder / rc.zip_name(tag)).write_bytes(b"PK an archive")
        sha = hashlib.sha256(b"PK an archive").hexdigest()
        (folder / f"{rc.zip_name(tag)}.sha256").write_text(f"{sha}  {rc.zip_name(tag)}\n")
        (folder / rc.notes_name(tag)).write_text("- x\n")
        prev = self.scratch("prev.json")
        prev.write_text(json.dumps(self.previous()))
        self.quiet(rc.write_manifest, str(folder), str(prev), tag, min_yalain, fix=fix)
        return folder, prev, sha

    def change(self):
        self.write("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n')
        self.pack("loot", "0.1.1")

    def test_the_manifest_names_one_layer_whose_pack_is_the_archive(self):
        self.change()
        folder, _, sha = self.release()
        m = json.loads((folder / "manifest.json").read_text())
        self.assertEqual(m, {
            "builder": BUILDER, "format": 2, "format_version": 1, "land": None, "previous": "v0.1.0",
            "release": "v0.2.0", "version": "0.2.0", "world": "test-world",
            "layers": [{"dataset_id": sha[:32], "digest": rc.digest(), "era": "eor", "id": "base",
                        "pack": {"asset": "yalain-world-v0.2.0.zip", "min_yalain": "0.9.0", "release": "v0.2.0",
                                 "sha256": sha, "size": len(b"PK an archive")},
                        "version": "0.2.0", "written": True}],
        })
        # Two spaces deep, its keys in order, one line feed at the end: the same tree gives the same bytes.
        self.assertEqual((folder / "manifest.json").read_text(), json.dumps(m, indent=2, sort_keys=True) + "\n")

    def test_a_dry_run_without_the_oldest_yalain_keeps_the_previous_release_s(self):
        self.change()
        folder, prev, _ = self.release(min_yalain="")
        m = json.loads((folder / "manifest.json").read_text())
        self.assertNotIn("min_yalain", m["layers"][0]["pack"])
        p = json.loads(prev.read_text())
        p["layers"][0]["pack"] = {"min_yalain": "0.8.1"}
        prev.write_text(json.dumps(p))
        self.quiet(rc.write_manifest, str(folder), str(prev), "v0.2.0", "")
        self.assertEqual(json.loads((folder / "manifest.json").read_text())["layers"][0]["pack"]["min_yalain"],
                         "0.8.1")

    def test_a_manifest_for_another_version_than_the_rule_s_is_refused(self):
        self.change()
        with self.assertRaises(SystemExit):
            self.release(tag="v0.1.1")
        self.release(tag="v0.1.1", fix=True)

    def test_verify_accepts_the_release_the_tag_states_and_nothing_else(self):
        self.change()
        folder, _, _ = self.release()
        builder = self.scratch("builder")
        builder.mkdir()
        (builder / "Cargo.lock").write_text("lock")
        subprocess.run(["git", "init", "-q"], cwd=builder, env=self.env, check=True)
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "b"], cwd=builder, env=self.env, check=True)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=builder, capture_output=True, text=True).stdout.strip()
        self.write("release.toml", RELEASE_TOML.replace(BUILDER, head)
                   .replace("1" * 64, hashlib.sha256(b"lock").hexdigest()))
        m = json.loads((folder / "manifest.json").read_text())
        m["builder"] = head
        (folder / "manifest.json").write_text(rc.dumps(m))
        sha = rc.sha256_of(folder / "manifest.json")
        said = "rustc 1.98.1 (48a229cea 2026-09-01)"
        self.quiet(rc.verify, str(builder), str(folder), said, sha)
        for why, spoil in (
            ("another manifest", lambda: rc.verify(str(builder), str(folder), said, "0" * 64)),
            ("another compiler", lambda: rc.verify(str(builder), str(folder), "rustc 1.99.0 (0 2026)", sha)),
            ("a file too many", lambda: ((folder / "extra.txt").write_text("x"),
                                         rc.verify(str(builder), str(folder), said, sha))),
        ):
            with self.subTest(why), self.assertRaises(SystemExit):
                self.quiet(spoil)
        (folder / "extra.txt").unlink()
        self.quiet(rc.verify, str(builder), str(folder), said, sha)
        (folder / "yalain-world-v0.2.0.zip").write_bytes(b"PK another archive")
        with self.assertRaises(SystemExit):
            self.quiet(rc.verify, str(builder), str(folder), said, sha)


class Versions(World):
    """A pack the last release held that changed must raise its version."""

    def unmoved(self):
        self.commit()
        return rc.unmoved("v0.1.0")

    def test_a_changed_pack_that_kept_its_version_is_refused(self):
        self.write("camps/server/rows.toml", "# camps, more\n")
        self.assertEqual(self.unmoved(), [("camps", "0.1.0", "0.1.0")])

    def test_a_changed_pack_that_moved_its_version_passes(self):
        self.write("camps/server/rows.toml", "# camps, more\n")
        self.pack("camps", "0.1.1")
        self.assertEqual(self.unmoved(), [])

    def test_a_new_file_in_a_released_pack_is_a_change(self):
        self.write("camps/server/landblocks/0101.toml", "# a landblock\n")
        self.assertEqual(self.unmoved(), [("camps", "0.1.0", "0.1.0")])

    def test_a_change_to_pack_toml_beside_its_version_is_a_change(self):
        self.write("quests/pack.toml", PACK.format(name="quests", version="0.1.0") + 'description = "More."\n')
        self.assertEqual(self.unmoved(), [("quests", "0.1.0", "0.1.0")])

    def test_moving_only_the_version_passes(self):
        self.pack("loot", "0.2.0")
        self.assertEqual(self.unmoved(), [])

    def test_a_new_pack_passes_at_any_version(self):
        self.pack("wilds", "0.1.0")
        self.write("wilds/server/rows.toml", "# wilds\n")
        self.assertEqual(self.unmoved(), [])

    def test_untouched_and_removed_packs_pass(self):
        self.git("rm", "-q", "-r", "loot")
        self.assertEqual(self.unmoved(), [])

    def test_a_file_moved_between_packs_changes_both(self):
        self.git("mv", "camps/server/rows.toml", "quests/server/camps.toml")
        self.assertEqual(self.unmoved(), [("camps", "0.1.0", "0.1.0"), ("quests", "0.1.0", "0.1.0")])

    def test_a_changed_pack_whose_version_went_down_is_refused(self):
        self.pack("camps", "0.2.0")
        self.commit()
        self.git("tag", "v0.1.5")
        self.pack("camps", "0.1.9")
        self.write("camps/server/rows.toml", "# camps, more\n")
        self.commit()
        self.assertEqual(rc.unmoved("v0.1.5"), [("camps", "0.2.0", "0.1.9")])

    def test_lowering_only_the_version_is_refused(self):
        self.pack("loot", "0.0.9")
        self.assertEqual(self.unmoved(), [("loot", "0.1.0", "0.0.9")])

    def test_a_version_compares_by_its_numbers_not_its_text(self):
        self.pack("loot", "0.10.0")
        self.assertEqual(self.unmoved(), [])

    def test_a_version_that_is_not_whole_numbers_is_refused(self):
        self.pack("loot", "0.2.0-beta")
        self.assertEqual(self.unmoved(), [("loot", "0.1.0", "0.2.0-beta")])


class Lock(World):
    WAS = {"wcid": {"w:guide": 100000, "w:door": 100001}, "place": {"w:inn": 5}}

    def test_a_lock_that_only_grew_passes(self):
        now = {"wcid": {**self.WAS["wcid"], "w:new": 100002}, "place": dict(self.WAS["place"]), "setup": {"w:x": 1}}
        self.assertEqual(rc.lock_faults(self.WAS, now), [])
        self.assertEqual(rc.lock_faults({}, now), [])

    def test_a_symbol_dropped_renumbered_or_its_id_given_away_is_refused(self):
        now = {"wcid": {"w:guide": 100003, "w:other": 100001}}
        self.assertEqual(rc.lock_faults(self.WAS, now), [
            "world.lock dropped [place] 'w:inn' (id 5)",
            "world.lock dropped [wcid] 'w:door' (id 100001)",
            "world.lock gave [wcid] 'w:other' the id 100001 that 'w:door' held",
            "world.lock renumbered [wcid] 'w:guide' from 100000 to 100003",
        ])
        now = {"wcid": {**self.WAS["wcid"], "w:copy": 100000}, "place": self.WAS["place"]}
        self.assertEqual(rc.lock_faults(self.WAS, now),
                         ["world.lock gave [wcid] 'w:copy' the id 100000 that 'w:guide' held"])

    def test_the_lock_is_compared_with_the_previous_release_s(self):
        self.write("world.lock", '[wcid]\n"w:guide" = 100000\n')
        self.commit()
        self.git("tag", "v0.2.0")
        self.write("world.lock", "# emptied\n")
        self.commit()
        self.assertEqual(rc.lock_grew("v0.1.0"), [])
        self.assertEqual(rc.lock_grew("v0.2.0"), ["world.lock dropped [wcid] 'w:guide' (id 100000)"])


class Command(Manifest):
    """`versions` over two manifests, as the workflow runs it."""

    def versions(self, *flags):
        folder, prev, _ = self.release()
        self.commit()
        return self.script("versions", str(prev), str(folder / "manifest.json"), *flags)

    def test_a_release_by_the_rule_with_its_packs_moved_passes(self):
        self.change()
        run = self.versions()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("v0.2.0 is numbered by the rule", run.stdout)

    def test_a_pack_that_kept_its_version_or_a_lock_that_shrank_is_refused(self):
        self.write("world.lock", '[wcid]\n"w:guide" = 100000\n')
        self.commit()
        self.git("tag", "-f", "-a", "v0.1.0", "-m", "v0.1.0")
        self.write("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n')
        self.write("world.lock", "# emptied\n")
        run = self.versions()
        self.assertEqual(run.returncode, 1, run.stdout)
        self.assertIn("loot changed since v0.1.0 but its version 0.1.0 isn't higher than the released 0.1.0",
                      run.stdout)
        self.assertIn("world.lock dropped [wcid] 'w:guide' (id 100000)", run.stdout)

    def test_a_patch_without_the_fix_is_refused(self):
        self.change()
        folder, prev, _ = self.release("v0.1.1", fix=True)
        self.commit()
        run = self.script("versions", str(prev), str(folder / "manifest.json"))
        self.assertEqual(run.returncode, 1)
        self.assertIn("v0.1.1 should be v0.2.0 (minor: the world's content changed)", run.stdout)
        run = self.script("versions", str(prev), str(folder / "manifest.json"), "--fix")
        self.assertEqual(run.returncode, 0, run.stdout)


class Before(World):
    def test_a_release_made_before_manifests_reads_as_its_tag_s_digest_and_version(self):
        was = rc.digest()
        self.write("loot/server/rows.toml", '[[row]]\nkey = "loot-1"\nn = 2\n')
        m = self.previous()
        self.assertEqual((m["release"], m["version"], m["format_version"], m["builder"], m["world"]),
                         ("v0.1.0", "0.1.0", 1, BUILDER, "test-world"))
        self.assertEqual(m["layers"], [{"id": "base", "dataset_id": "", "era": "eor", "written": True,
                                        "digest": was, "version": "0.1.0", "pack": None}])


if __name__ == "__main__":
    unittest.main()
