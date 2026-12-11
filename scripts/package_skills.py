"""Build the nine standalone nsfc-phd application skills with the standard library."""

import argparse
import io
import json
import re
import tempfile
from pathlib import Path
from urllib.parse import urljoin
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "assets/downloads/nsfc-phd-application-skills.zip"
PUBLIC_REFERENCES = "https://github.com/naturedu/nsfc-phd/blob/main/references/"
OFFLINE_INDEX = "references/experience-anonymous.json"

# Stable install names stay separate from the wording in the workflow document.
WORKFLOWS = {
    "怎样从已有研究中选题": (
        "topic", "根据研究记录、预实验或已有题目，为博士生国自然项目比较候选科学问题与证据缺口。",
    ),
    "怎样讲清本人贡献和博士论文的关系": (
        "contribution", "为博士生国自然申请核对本人贡献、学位论文与团队项目的研究边界，逐项对应可回查的证据。",
    ),
    "怎样判断研究设计能否回答问题": (
        "research-design", "检查博士生国自然项目的研究目标、对照、数据和方法能否支持拟作出的科学判断。",
    ),
    "怎样检验研究基础和可行性": (
        "feasibility", "根据博士生国自然申请人的前期数据、资源、合作条件和可用时间，识别可行性缺口及备选路径。",
    ),
    "怎样自查申请书": (
        "draft-review", "审读博士生国自然的申请草稿或摘要，定位科学问题、设计、证据与表达之间的不一致，形成修改清单。",
    ),
    "怎样准备院系或学校推荐": (
        "nomination", "依据当年本单位通知，为博士生国自然的院系遴选、校级推荐与报送编排日程，核查材料缺口。",
    ),
    "怎样处理函评意见": (
        "mail-review", "把博士生国自然的书面评议意见与送审稿逐条对照，形成复核表；只有草稿时可模拟通讯评审。",
    ),
    "怎样演练会评": (
        "panel-review", "按博士生国自然本轮答辩通知准备计时汇报、核对本人贡献，针对实际薄弱处演练专家追问。",
    ),
    "怎样复盘并准备下一轮": (
        "resubmission", "根据博士生国自然的旧稿、已有反馈和正式结果复盘，安排下一轮需要补证、改设计或改表达的工作。",
    ),
}


def read_workflows():
    source = (ROOT / "references/application-workflows.md").read_text(encoding="utf-8")
    pieces = re.split(r"^## (.+)$", source, flags=re.MULTILINE)
    headings = pieces[1::2]
    if len(headings) != len(WORKFLOWS) or set(headings) != set(WORKFLOWS):
        raise ValueError("Workflow headings changed. Update WORKFLOWS to match the document.")

    for heading, body in zip(headings, pieces[2::2]):
        if not body.strip():
            raise ValueError(f"Missing instructions for {heading}")
        # Resolve the workflow document's inline links before adding the skill's local link.
        body = re.sub(
            r"(?<=\]\()([^()\s]+)(?=\))",
            lambda match: urljoin(PUBLIC_REFERENCES + "application-workflows.md", match[1]),
            body.strip(),
        )
        suffix, description = WORKFLOWS[heading]
        name = "nsfc-phd-" + suffix
        skill = f"""---
name: {name}
description: {json.dumps(description, ensure_ascii=False)}
---

# {heading}

适用于国家自然科学基金青年学生基础研究项目（博士研究生）。核对资格、格式和时间时，以申请年度及相应组织单位的正式通知为准。

{body}

需要案例时，打开本目录内的[匿名经验索引]({OFFLINE_INDEX})，按主题、资料类型或年份选取相符记录。函评与会评的独立摘录分别保存在 `mail_review` 和 `panel_review` 字段。有记录时可循 `url` 回看来源，标明是申请人所述、活动记录还是机构报道。
"""
        yield name, skill


def read_anonymous_index():
    dated = sorted((ROOT / "data").glob("experience-anonymous-????-??-??.json"))
    if not dated:
        raise FileNotFoundError("No dated anonymous experience index found")
    content = dated[-1].read_text(encoding="utf-8")
    records = json.loads(content)
    if not isinstance(records, list) or not records:
        raise ValueError("Expected a nonempty anonymous experience index")
    return content


def add_file(archive, path, content):
    # Stored entries avoid compressor-specific differences in this small text bundle.
    entry = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, content.encode("utf-8"))


def build(output):
    data = read_anonymous_index()
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, skill in read_workflows():
            add_file(archive, f"{name}/SKILL.md", skill)
            add_file(archive, f"{name}/{OFFLINE_INDEX}", data)

    output.parent.mkdir(parents=True, exist_ok=True)
    # Publish only a complete archive, including when two callers build concurrently.
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        temporary_path.write_bytes(buffer.getvalue())
        temporary_path.replace(output)
    finally:
        temporary_path.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    build(args.output)
    print(args.output)
