"""Names and public rules shared by the simulator and evaluation entry points."""
import json
from pathlib import Path
from upgrades.maps import ORDERS, make_level
from upgrades.overflow import ORDER as OVERFLOW, load_overflow
from evaluation.suite import CATALOG, NAMES as TASK_NAMES

ROOT = Path(__file__).resolve().parent
ORIGINAL = "split-crown-01"
BASICS = json.loads((ROOT/"basic_levels.json").read_text())
ADVANCED = json.loads((ROOT/"advanced/levels.json").read_text())
REPAIRS = {"shift-change": ROOT/"repairs/shift-change"}
CURATED_METADATA = json.loads((ROOT/"tasks/catalog.json").read_text("utf8"))
CURATED = {name: ROOT/"tasks"/name for name in CURATED_METADATA}
EXTENSION = {TASK_NAMES[r['id']]: ROOT/'tasks'/TASK_NAMES[r['id']]
             for r in CATALOG if r.get('batch') == 'extension'}
UPGRADES = (*ORDERS, OVERFLOW, *(TASK_NAMES[r['id']] for r in CATALOG
            if r.get('batch') == 'extension' and r['family'] == 'retrofit'))
REPAIR_TASKS = {TASK_NAMES[r['id']] for r in CATALOG if r['family'] == 'repair'}
LAYER_TASKS = tuple(dict.fromkeys((*ADVANCED, *REPAIRS, *UPGRADES, *CURATED, *EXTENSION)))
TASKS = [*BASICS, ORIGINAL, *LAYER_TASKS]
TASK_IDS = {name: identifier for identifier, name in TASK_NAMES.items()}


def lesson_name(value):
    """Resolve a public SF identifier or the original lesson name."""
    return TASK_NAMES.get(value, value)


def task_id(value):
    return TASK_IDS[lesson_name(value) or ORIGINAL]


def load_level(name):
    name = lesson_name(name)
    if name in EXTENSION:
        level = json.loads((EXTENSION[name]/'level.json').read_text('utf8'))
        if 'upgrade_sites' in level:
            level['upgrade_sites'] = tuple(map(tuple, level['upgrade_sites']))
        return level
    if name == OVERFLOW:
        return load_overflow()
    if name in UPGRADES:
        return make_level(name)
    if name in REPAIRS:
        folder = REPAIRS[name]
        level = json.loads((folder/"level.json").read_text("utf8"))
        level["saved_layout"] = json.loads((folder/"save.json").read_text("utf8"))
        return level
    if name in CURATED:
        return json.loads((CURATED[name]/"level.json").read_text("utf8"))
    if not name or name == ORIGINAL:
        return json.loads((ROOT/"level.json").read_text())
    if name in ADVANCED:
        level = dict(ADVANCED[name])
        # shapez uses NE, SE, SW, NW. Factory uses NW, NE, SE, SW.
        level["target"] = ":".join(layer[-2:] + layer[:-2] for layer in level["original_code"].split(":"))
        return level
    return dict(width=13, height=8, rocks=[], budget=6, max_devices=1,
                warmup=8, window=18, windows=2, minimum=3, **BASICS[name])


def rules_for(name, layer_view=True):
    name = lesson_name(name)
    if name in EXTENSION:
        return (EXTENSION[name]/'task.md').read_text('utf8')
    if name == OVERFLOW:
        return (ROOT/"upgrades/overflow-task.md").read_text("utf8")
    if name in UPGRADES:
        return (ROOT/"upgrades/task.md").read_text("utf8")
    if name in REPAIRS:
        return (REPAIRS[name]/"task.md").read_text("utf8")
    if name in ADVANCED or name in CURATED:
        level = load_level(name)
        rules = (ROOT/"advanced/rules.md").read_text("utf8").replace("{budget}", str(level["budget"]))
        if name in CURATED:
            rules = rules.replace("冷启动预热 40 拍后连续计算三个 60 拍窗口，每窗至少 7 件正确品且零错品。",
                f"冷启动预热 {level['warmup']} 拍后连续计算 {level['windows']} 个 {level['window']} 拍窗口，"
                f"每窗至少 {level['minimum']} 件正确品且零错品。")
            rules = (CURATED[name]/"task.md").read_text("utf8")+"\n\n"+rules
            if name in REPAIR_TASKS:
                rules = rules.replace("根据画面订单，从空地图建造一条持续生产的流水线。", "根据画面订单，修复当前存档中的流水线。")
                rules = rules.replace("reset 清空布局", "reset 重载初始交接存档与现场状态")
                rules = rules.replace("submit 锁定当前布局", "submit 锁定当前布局；可选 diagnosis 仅留作分析记录，不影响自动判分")
        if layer_view:
            rules += "\n" + (ROOT/"advanced/feedback.md").read_text("utf8")
        return rules
    return (ROOT/("basics/rules.md" if name in BASICS else "agent_rules.md")).read_text("utf8")
