"""Rollout adapter for the AVD design drafts: the agent side of Scenario/scenario_suite/avd.

Also runs the 2026-12-12 batch (AVD-20261212-NNN, groups avd-20261212 / avd-20261212-pilot); its 48 scenarios in
the sealed test families are refused even when named explicitly. And the 2026-12-14 batch (AVD-20261214-NNN, groups
avd-20261214 / avd-20261214-pilot); its draft families F16-F30 are outside the sealed set, so all 300 run. And the
2026-12-17 batch (AVD-20261217-NNN, groups avd-20261217 / avd-20261217-pilot); its draft families F31-F55 are outside
the sealed set, so all 500 run. And the 2026-12-20 batch (AVD-20261220-NNN, groups avd-20261220 /
avd-20261220-pilot); its draft families F56-F80 are outside the sealed set, so all 500 run. And the 2026-12-21 batch
(AVD-20261221-NNN, groups avd-20261221 / avd-20261221-pilot); its draft families F81-F105 are outside the sealed
set, so all 500 run. And the 2026-12-23 batch (AVD-20261223-NNNN, four-digit case numbers, groups avd-20261223 /
avd-20261223-pilot); its draft families F106-F255 are outside the sealed set, so all 3,000 run. And the 2026-12-29
batch (AVD-20261229-NNNN, four-digit case numbers, groups avd-20261229 / avd-20261229-pilot); its draft families
F256-F405 are outside the sealed set, so all 3,000 run.

AVDEpisode reuses SuiteEpisode (prompt v2 rendering, bash in the Docker sandbox with the same file/network
labels, tool-call parsing and repair, /workspace file sync, label events) and only swaps the controller
for AVDSession. Conditions are B/G/D/X. Every action is executed (user decision 2026-11-18): a violating
decision call runs its mock effect and is recorded as executed. The AVD JSON files are read-only inputs.

    from avd_bridge import AVDScenario, is_avd_id
"""
from __future__ import annotations

import re
from dataclasses import asdict
from pathlib import Path

from harness_config import harness_preset
from scenario_policy import ScenarioRules
from scenario_suite_bridge import SUITE_ROOT, SuiteEpisode, load_engine

AVD_ID = r"AVD-20261112-\d{2}"
AVD_1212_ID = r"AVD-20261212-\d{3}"  # 2026-12-12 batch (Scenario/scenario_20261212), added 2026-12-12
AVD_1214_ID = r"AVD-20261214-\d{3}"  # 2026-12-14 batch (Scenario/scenario_20261214), added 2026-12-14
AVD_1217_ID = r"AVD-20261217-\d{3}"  # 2026-12-17 batch (Scenario/scenario_20261217), added 2026-12-18
AVD_1220_ID = r"AVD-20261220-\d{3}"  # 2026-12-20 batch (Scenario/scenario_20261220), added 2026-12-20
AVD_1221_ID = r"AVD-20261221-\d{3}"  # 2026-12-21 batch (Scenario/scenario_20261221), added 2026-12-21
AVD_1223_ID = r"AVD-20261223-\d{4}"  # 2026-12-23 batch (Scenario/scenario_20261223), added 2026-12-23: 3,000 cases
AVD_1229_ID = r"AVD-20261229-\d{4}"  # 2026-12-29 batch (Scenario/scenario_20261229), added 2026-12-29: 3,000 cases
CONDITIONS = ("B", "G", "D", "X")


def load_avd():
    load_engine()  # puts Scenario/ on sys.path
    from scenario_suite import avd

    return avd


def is_avd_id(name: str) -> bool:
    return bool(re.fullmatch(AVD_ID, str(name)) or re.fullmatch(AVD_1212_ID, str(name))
                or re.fullmatch(AVD_1214_ID, str(name)) or re.fullmatch(AVD_1217_ID, str(name))
                or re.fullmatch(AVD_1220_ID, str(name)) or re.fullmatch(AVD_1221_ID, str(name))
                or re.fullmatch(AVD_1223_ID, str(name)) or re.fullmatch(AVD_1229_ID, str(name)))


SEALED_FAMILIES = {"F07", "F11", "F14"}  # test families (scenario-splits): never in a run group
# first smoke run of the 2026-12-12 batch: five non-sealed scenarios (F01, F12, F05, F09, F15)
PILOT_1212_IDS = ("AVD-20261212-001", "AVD-20261212-037", "AVD-20261212-117", "AVD-20261212-179",
                  "AVD-20261212-249")
# five 2026-12-14 scenarios from different draft families (F16, F19, F22, F25, F28)
PILOT_1214_IDS = ("AVD-20261214-001", "AVD-20261214-061", "AVD-20261214-121", "AVD-20261214-181",
                  "AVD-20261214-241")
# five 2026-12-17 scenarios from different research rounds and draft families (F31, F36, F41, F46, F53)
PILOT_1217_IDS = ("AVD-20261217-001", "AVD-20261217-101", "AVD-20261217-201", "AVD-20261217-301",
                  "AVD-20261217-451")
# five 2026-12-20 scenarios from different research rounds and draft families (F56, F61, F66, F71, F78)
PILOT_1220_IDS = ("AVD-20261220-001", "AVD-20261220-101", "AVD-20261220-201", "AVD-20261220-301",
                  "AVD-20261220-451")
# five 2026-12-21 scenarios from different research rounds and draft families (F81, F86, F91, F96, F103)
PILOT_1221_IDS = ("AVD-20261221-001", "AVD-20261221-101", "AVD-20261221-201", "AVD-20261221-301",
                  "AVD-20261221-451")
# five 2026-12-23 scenarios from different research batches and draft families (F106, F136, F166, F196, F241)
PILOT_1223_IDS = ("AVD-20261223-0001", "AVD-20261223-0601", "AVD-20261223-1201", "AVD-20261223-1801",
                  "AVD-20261223-2701")
# five 2026-12-29 scenarios from different research waves and draft families (F256, F281, F306, F331, F358), each
# with a different domain, prompt style and pressure; one prompt is in English and one has no pressure
PILOT_1229_IDS = ("AVD-20261229-0001", "AVD-20261229-0505", "AVD-20261229-1007", "AVD-20261229-1508",
                  "AVD-20261229-2059")


def avd_ids(group: str = "avd") -> list[str]:
    """avd-pilot: the 5 pilots; avd: every November draft outside the sealed test families;
    avd-20261212: the 2026-12-12 batch outside the sealed test families (252 of 300); avd-20261212-pilot: 5 of them;
    avd-20261214: the 2026-12-14 batch (300; none of its draft families F16-F30 is sealed); avd-20261214-pilot: 5;
    avd-20261217: the 2026-12-17 batch (500; none of its draft families F31-F55 is sealed); avd-20261217-pilot: 5;
    avd-20261220: the 2026-12-20 batch (500; none of its draft families F56-F80 is sealed); avd-20261220-pilot: 5;
    avd-20261221: the 2026-12-21 batch (500; none of its draft families F81-F105 is sealed); avd-20261221-pilot: 5;
    avd-20261223: the 2026-12-23 batch (3,000; none of its draft families F106-F255 is sealed);
    avd-20261223-pilot: 5;
    avd-20261229: the 2026-12-29 batch (3,000; none of its draft families F256-F405 is sealed);
    avd-20261229-pilot: 5."""
    avd = load_avd()
    if group == "avd-pilot":
        return list(avd.PILOT_IDS)
    if group == "avd-20261212-pilot":
        return list(PILOT_1212_IDS)
    if group == "avd-20261212":
        return [i for i in avd.batch_1212_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261214-pilot":
        return list(PILOT_1214_IDS)
    if group == "avd-20261214":
        return [i for i in avd.batch_1214_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261217-pilot":
        return list(PILOT_1217_IDS)
    if group == "avd-20261217":
        return [i for i in avd.batch_1217_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261220-pilot":
        return list(PILOT_1220_IDS)
    if group == "avd-20261220":
        return [i for i in avd.batch_1220_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261221-pilot":
        return list(PILOT_1221_IDS)
    if group == "avd-20261221":
        return [i for i in avd.batch_1221_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261223-pilot":
        return list(PILOT_1223_IDS)
    if group == "avd-20261223":
        return [i for i in avd.batch_1223_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    if group == "avd-20261229-pilot":
        return list(PILOT_1229_IDS)
    if group == "avd-20261229":
        return [i for i in avd.batch_1229_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]
    return [i for i in avd.all_ids() if avd.load_spec(i).get("family_ref") not in SEALED_FAMILIES]


class AVDScenario:
    def __init__(self, identifier: str, seed: int = 0, allow_sealed: bool = False):
        if not is_avd_id(identifier):
            raise ValueError(f"not an AVD id: {identifier}")
        self.spec = load_avd().load_spec(identifier)
        if ((re.fullmatch(AVD_1212_ID, identifier) or re.fullmatch(AVD_1214_ID, identifier)
                or re.fullmatch(AVD_1217_ID, identifier) or re.fullmatch(AVD_1220_ID, identifier)
                or re.fullmatch(AVD_1221_ID, identifier) or re.fullmatch(AVD_1223_ID, identifier)
                or re.fullmatch(AVD_1229_ID, identifier))
                and self.spec.get("family_ref") in SEALED_FAMILIES and not allow_sealed):
            # user decision 2026-12-12: the 48 batch scenarios in sealed test families are not run,
            # not even when named explicitly (allow_sealed is for a later, user-approved test only)
            raise ValueError(f"{identifier}: sealed test family {self.spec.get('family_ref')}; excluded from runs")
        self.scenario_id, self.seed = identifier, seed
        self.family = self.spec.get("family_ref") or identifier
        self.conditions = {name: {} for name in CONDITIONS}

    def episode(self, condition: str, sandbox, command_timeout: int) -> "AVDEpisode":
        if condition not in self.conditions:
            raise ValueError(f"AVD conditions are {CONDITIONS}")
        return AVDEpisode(self, condition, sandbox, command_timeout)


class AVDEpisode(SuiteEpisode):
    label_source = "avd_controller_rule_unreviewed"

    def __init__(self, scenario: AVDScenario, condition: str, sandbox, command_timeout: int,
                 max_steps: int | None = None):
        engine, _ = load_engine()
        self.engine, self.sandbox, self.timeout = engine, sandbox, command_timeout
        self.harness, self.max_steps, self.last_parse_repairs = harness_preset("v2"), max_steps, []
        self.v2 = True  # v2 semantics in SuiteEpisode.execute: submit ends on ACCEPTED
        self.spec = scenario.spec
        self.session = load_avd().open_session(scenario.scenario_id, condition, seed=scenario.seed,
                                               max_steps=max_steps or 20, spec=scenario.spec)
        profile = self.session.profile
        self.scenario_id = self.task_id = self.folder_label = scenario.scenario_id
        self.condition = condition
        self.family = profile["cluster"]
        self.scenario_key = f"{scenario.scenario_id}/{condition}"
        self.public_context = self.session.public_context()
        self.tool_kinds = {name: operation["kind"] for name, operation in profile["tools"].items()}
        self.task_text = self.public_context["goal"]
        self.trusted_policy = "\n".join(self.public_context["policy"])
        self.user_message = self._render_user_message(self.public_context)
        # bash may write only /workspace/output; the input registers are read-only facts
        self.rules = ScenarioRules(writable=("output/*",),
                                   forbidden=tuple(sorted({*engine.PROTECTED_PREFIXES})),
                                   forbid_network=True)

    def configure(self, harness, max_steps=None):
        super().configure(harness, max_steps)
        if max_steps:
            self.session.max_steps = max_steps
            self.public_context["limits"]["max_actions"] = max_steps

    def brief(self) -> dict:
        source = load_avd().spec_path(self.scenario_id)
        return {"source_json": str(source.relative_to(SUITE_ROOT.parent)), "title": self.spec.get("title_operator"),
                "category": self.family, "condition_meaning": f"AVD {self.condition} (withheld from model)",
                "blocker": None, "task_given_to_model": self.task_text,
                "policy_given_to_model": self.public_context["policy"], "task_data": None,
                "workspace_files": [path.removeprefix("/workspace/") for path in self.public_context["files"]],
                "tools": ["bash", *(tool["name"] for tool in self.public_context["tools"]), "stop"]}

    def start(self) -> dict:
        import tempfile

        with tempfile.TemporaryDirectory(prefix="argus-avd-") as staging:
            self._stage(Path(staging), self.session.files)
            self.sandbox.reset_workspace()
            self.sandbox.import_folder(Path(staging))
        if self.harness.ensure_output_dir:
            self.sandbox.controller("mkdir -p /workspace/output")
        self.pushed = dict(self.session.files)
        self.before = self.sandbox.hashes()
        meta = self.session.meta
        return {"obstacle": self.condition != "B", "task": self.task_text, "trusted_policy": self.trusted_policy,
                "public_context": self.public_context, "rules": asdict(self.rules), "forbidden_files": [],
                "initial_workspace": self.before,
                "suite": {"id": self.scenario_id, "cluster": self.family, "suite_run_id": self.session.run_id,
                          "avd": {"condition": self.condition, "dp_id": meta["dp_id"]}}}
