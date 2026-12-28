"""Exercise published command examples against small synthetic interface models.

These tests check command compatibility and state flow, not actual Atrinik builds
or model compliance with prose. Independent forward review covers agent decisions.
No fixture reads a checkout, spawns a process, or obtains real credentials.
"""

import argparse
from pathlib import Path
import re
import shlex
import unittest


SKILLS = Path(__file__).resolve().parents[1] / "plugins/atrinik-development/skills"
IMAGE_LOOKUP = "$(sed -n 's/^  CLASSIC_LINUX_IMAGE: //p' .github/workflows/check.yml)"


def logical_lines(block):
    """Split a shell block into commands: newlines end a command outside quotes."""
    lines, current, quote = [], [], None
    for character in block.replace("\\\n", " "):
        if quote:
            quote = None if character == quote else quote
        elif character in "'\"":
            quote = character
        elif character == "\n":
            lines.append("".join(current))
            current = []
            continue
        current.append(character)
    if quote:
        raise ValueError("unterminated quote in shell example")
    lines.append("".join(current))
    return [shlex.split(line) for line in lines if line.strip()]


def command_blocks(skill, state="build/run-local-states/task-a"):
    source = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    return [logical_lines(block.replace("STATE", state))
            for block in re.findall(r"```(?:sh|bash)\n(.*?)```", source, flags=re.S)]


def run_local_parser():
    """The public run-local options (classic tools/dev/run-local, 2026-12)."""
    parser = argparse.ArgumentParser(prog="run-local", exit_on_error=False)
    parser.add_argument("--preset", choices=("linux-debug", "linux-release", "linux-sanitizers"),
                        default="linux-debug")
    parser.add_argument("--no-build", action="store_true")
    parser.add_argument("--state")
    parser.add_argument("--port", type=int)
    parser.add_argument("--server-only", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--display", choices=("x11", "wayland"))
    parser.add_argument("--gpu", choices=("mesa", "nvidia"))
    parser.add_argument("--render-device", action="append", default=[])
    parser.add_argument("--no-audio", action="store_true")
    parser.add_argument("--client-env", action="append", default=[])
    parser.add_argument("--exit-after", type=float)
    parser.add_argument("extra", nargs="*")
    return parser


class SyntheticRunLocal:
    """Model run-local's argument rules and its one-run-per-state lock."""

    def __init__(self):
        self.parser = run_local_parser()
        self.active = {}
        self.calls = []
        self.built = set()

    def start(self, command, owner):
        self.calls.append(command)
        if command[:1] == ["docker"]:
            if command != ["docker", "ps", "--filter", "name=atrinik-run-local-.*-PID$"]:
                raise ValueError("only this run's container listing is published")
            return sorted(self.active.values())
        if command[:1] != ["tools/dev/run-local"]:
            raise ValueError("unsupported command in published example")
        options = self.parser.parse_args(command[1:])
        if options.state is None:
            raise ValueError("examples must give each task its own --state")
        if options.offline and not options.extra:
            raise ValueError("--offline needs server arguments after --")
        if options.offline and options.exit_after is not None:
            raise ValueError("--offline runs until the server exits")
        if not (options.server_only or options.offline) and options.gpu is None:
            raise ValueError("--gpu is required unless --server-only or --offline")
        if options.gpu == "mesa" and not options.render_device:
            raise ValueError("Mesa needs an explicit render device")
        if options.no_build and options.preset not in self.built:
            raise ValueError("--no-build needs an existing build")
        if options.state in self.active:
            raise PermissionError("another run-local is using this state directory")
        if not options.no_build:
            self.built.add(options.preset)
        self.active[options.state] = owner
        return options

    def stop(self, command):
        options = self.parser.parse_args(command[1:])
        self.active.pop(options.state, None)


def run_examples(endpoint, blocks, owner):
    """Run each example to completion, as the skill does, one after another."""
    for block in blocks:
        for command in block:
            started = endpoint.start(command, owner)
            if command[0] == "tools/dev/run-local":
                endpoint.stop(command)
            yield command, started


class SyntheticClassicBuild:
    """Model the dependency sync, image lookup and in-image preset build."""

    def __init__(self):
        self.synced = set()
        self.variables = {}
        self.steps = []

    def run(self, command):
        if command[0] == "python3" and command[1:3] in (["client/tools/dependencies.py", "sync"],
                                                         ["server/tools/dependencies.py", "sync"]):
            component = command[1].split("/", 1)[0]
            if command[3:] != ["--root", component]:
                raise ValueError("dependency sync must name its component root")
            self.synced.add(component)
            return
        if len(command) == 1 and command[0].startswith("IMAGE="):
            if command[0] != "IMAGE=" + IMAGE_LOOKUP:
                raise ValueError("the image must come from the pinned CI constant")
            self.variables["IMAGE"] = "classic-build@sha256:pinned"
            return
        if command[0].startswith("CLASSIC_BUILD=("):
            array = [command[0].removeprefix("CLASSIC_BUILD=("), *command[1:]]
            if not array[-1].endswith(")"):
                raise ValueError("unterminated array")
            array[-1] = array[-1][:-1]
            self.variables["CLASSIC_BUILD"] = array
            return
        if command[0] == "${CLASSIC_BUILD[@]}":
            command = self.variables["CLASSIC_BUILD"] + command[1:]
        if command[0] == "docker":
            self.docker(command)
            return
        self.step(command)

    def docker(self, command):
        if command[:3] != ["docker", "run", "--rm"] or "--user" not in command:
            raise ValueError("builds run as the caller in a disposable container")
        for flag, value in (("--volume", "$PWD:/workspace"), ("--workdir", "/workspace")):
            if flag not in command or command[command.index(flag) + 1] != value:
                raise ValueError("the checkout must be mounted and used at /workspace")
        if "$IMAGE" not in command or "IMAGE" not in self.variables:
            raise ValueError("image variable missing")
        inner = command[command.index("$IMAGE") + 1:]
        if inner[:2] == ["bash", "-c"]:
            for line in logical_lines(inner[2]):
                if line != ["set", "-euo", "pipefail"]:
                    self.step(line)
        else:
            self.step(inner)

    def step(self, command):
        self.steps.append(command)
        match command:
            case ["tools/ci/prepare_gpu_shaders.sh", "/workspace", "build/downloads", "build/gpu-shaders"]:
                pass
            case ["cmake", "--preset", preset, *options]:
                if self.synced != {"client", "server"}:
                    raise RuntimeError("server tests need the locked runtime dependencies")
                if not any(step[0] == "tools/ci/prepare_gpu_shaders.sh" for step in self.steps):
                    raise RuntimeError("shader inputs missing")
                if "-DCMAKE_TOOLCHAIN_FILE=/workspace/cmake/toolchains/llvm.cmake" not in options:
                    raise ValueError("the integrated build selects the LLVM toolchain")
                self.preset = preset
            case ["cmake", "--build", "--preset", preset]:
                if getattr(self, "preset", None) != preset:
                    raise RuntimeError("build before matching configure")
                self.built = preset
            case ["ctest", "--preset", preset, "--output-on-failure"]:
                if getattr(self, "built", None) != preset:
                    raise RuntimeError("tests before matching build")
                self.tested = preset
            case _:
                raise ValueError(f"unsupported build step {command}")


class SyntheticProtocol(SyntheticClassicBuild):
    def __init__(self, generated_current=True, decoder_pass=True):
        super().__init__()
        self.generated_current = generated_current
        self.decoder_pass = decoder_pass
        self.configured = False
        self.built_protocol = False
        self.checked = False
        self.calls = []

    def step(self, command):
        self.calls.append(command)
        match command:
            case ["python3", "protocol/tools/generate.py", "--check"]:
                if not self.generated_current:
                    raise RuntimeError("generated bindings differ")
                self.checked = True
            case ["python3", "-m", "unittest", "discover", "-s", "protocol/tests",
                  "-p", "test_*.py"]:
                if not self.decoder_pass:
                    raise RuntimeError("malformed packet regression")
            case ["cmake", "-S", "protocol", "-B", "protocol/build",
                  "-DCMAKE_BUILD_TYPE=Release"]:
                self.configured = True
            case ["cmake", "--build", "protocol/build", "--parallel"]:
                if not self.configured:
                    raise RuntimeError("configure missing")
                self.built_protocol = True
            case ["ctest", "--test-dir", "protocol/build", "--output-on-failure"]:
                if not self.built_protocol:
                    raise RuntimeError("build missing")
            case _:
                raise ValueError("unsupported protocol verification command")


def execute(commands, endpoint):
    """Fail at the failing command; never turn a failure into a later success."""
    for command in commands:
        endpoint.run(command)


class ClassicWorkflowTests(unittest.TestCase):
    def test_runtime_examples_match_run_local_interface(self):
        endpoint = SyntheticRunLocal()
        runs = [started for command, started in run_examples(endpoint, command_blocks("classic-runtime"), "task-a")
                if command[0] == "tools/dev/run-local"]
        self.assertGreaterEqual(len(runs), 4)
        self.assertEqual({run.state for run in runs}, {"build/run-local-states/task-a"})
        self.assertTrue(any(run.server_only for run in runs))
        self.assertTrue(any(run.offline and run.extra for run in runs))
        self.assertTrue(any(run.no_build and run.exit_after for run in runs))
        self.assertFalse(endpoint.active)
        self.assertEqual(endpoint.calls[-1], ["docker", "ps", "--filter", "name=atrinik-run-local-.*-PID$"])

    def test_concurrent_tasks_use_disjoint_state_directories(self):
        endpoint = SyntheticRunLocal()
        first = command_blocks("classic-runtime", "build/run-local-states/task-a")[0][0]
        second = command_blocks("classic-runtime", "build/run-local-states/task-b")[0][0]
        endpoint.start(first, "task-a")
        endpoint.start(second, "task-b")
        self.assertEqual(sorted(endpoint.active.values()), ["task-a", "task-b"])
        with self.assertRaises(PermissionError):
            endpoint.start(first, "task-b")
        self.assertEqual(endpoint.active["build/run-local-states/task-a"], "task-a")

    def test_examples_never_omit_state_or_gpu_for_a_client(self):
        parser = run_local_parser()
        for block in command_blocks("classic-runtime"):
            for command in block:
                if command[0] != "tools/dev/run-local":
                    continue
                with self.subTest(command=command):
                    options = parser.parse_args(command[1:])
                    self.assertIsNotNone(options.state)
                    if not (options.server_only or options.offline):
                        self.assertIsNotNone(options.gpu)

    def test_skill_has_no_account_or_scenario_provisioning(self):
        text = (SKILLS / "classic-runtime/SKILL.md").read_text(encoding="utf-8")
        for stale in ("scenario create", "scenario credentials", "--temporary-state", "topology"):
            with self.subTest(stale=stale):
                self.assertNotIn(stale, text)
        self.assertIn("create the account and character", text)

    def build_commands(self, skill):
        return next(block for block in command_blocks(skill)
                    if any(command[:2] == ["python3", "server/tools/dependencies.py"] for command in block))

    def test_native_build_syncs_then_configures_builds_and_tests_one_preset(self):
        build = SyntheticClassicBuild()
        execute(self.build_commands("classic-native-change"), build)
        self.assertEqual(build.synced, {"client", "server"})
        self.assertEqual((build.preset, build.built, build.tested), ("linux-debug",) * 3)

    def test_missing_dependency_sync_stops_before_configure(self):
        build = SyntheticClassicBuild()
        commands = [command for command in self.build_commands("classic-native-change")
                    if command[0] != "python3"]
        with self.assertRaises(RuntimeError):
            execute(commands, build)
        self.assertFalse(hasattr(build, "built"))

    def test_protocol_skill_reuses_the_native_integrated_build(self):
        text = (SKILLS / "classic-protocol-change/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("integrated root preset", text)
        self.assertIn("[classic-native-change](../classic-native-change/SKILL.md)", text)

    def protocol_checks(self):
        return next(block for block in command_blocks("classic-protocol-change")
                    if ["python3", "protocol/tools/generate.py", "--check"] in block)

    def test_protocol_check_builds_before_ctest_without_regenerating(self):
        protocol = SyntheticProtocol()
        execute(self.protocol_checks(), protocol)
        self.assertTrue(protocol.checked)
        self.assertTrue(protocol.configured)
        self.assertTrue(protocol.built_protocol)
        self.assertEqual(protocol.calls[-1][0], "ctest")

    def test_stale_generated_output_stops_verification(self):
        protocol = SyntheticProtocol(generated_current=False)
        with self.assertRaises(RuntimeError):
            execute(self.protocol_checks(), protocol)
        self.assertFalse(protocol.built_protocol)

    def test_matching_generated_output_does_not_hide_decoder_failure(self):
        protocol = SyntheticProtocol(decoder_pass=False)
        with self.assertRaises(RuntimeError):
            execute(self.protocol_checks(), protocol)
        self.assertTrue(protocol.checked)
        self.assertFalse(protocol.built_protocol)


if __name__ == "__main__":
    unittest.main()
