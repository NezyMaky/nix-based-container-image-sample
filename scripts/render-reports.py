import json
import os
import shutil
import sys
from collections import Counter
from html import escape
from pathlib import Path


def table(headers, rows):
    headings = "".join(f"<th scope='col'>{escape(header)}</th>" for header in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{escape(str(value or '—'))}</td>" for value in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table>"


def render_image(reports, directory, name):
    image = reports / directory
    sbom = json.loads((image / "sbom.syft.json").read_text(encoding="utf-8"))
    scan = json.loads((image / "vulnerabilities.json").read_text(encoding="utf-8"))
    packages = sorted(
        (item["name"], item["version"], item["type"]) for item in sbom["artifacts"]
    )
    matches = scan["matches"]
    counts = Counter(match["vulnerability"]["severity"] for match in matches)
    summary = " · ".join(f"{escape(severity)} {count}" for severity, count in sorted(counts.items()))
    vulnerabilities = [
        (
            match["artifact"]["name"],
            match["artifact"]["version"],
            match["vulnerability"]["id"],
            match["vulnerability"]["severity"],
            ", ".join(match["vulnerability"].get("fix", {}).get("versions") or []),
        )
        for match in matches
    ]
    findings = (
        table(("パッケージ", "バージョン", "脆弱性 ID", "深刻度", "修正バージョン"), vulnerabilities)
        if vulnerabilities else "<p>検出された脆弱性はありません。</p>"
    )
    return f"""
<section id="{directory}">
  <h3>{escape(name)}</h3>
  <p>{len(packages)} パッケージ · {len(matches)} 件の脆弱性検出{f"（{summary}）" if summary else ""}</p>
  <p><a href="{directory}/sbom.spdx.json">SPDX JSON</a> ·
     <a href="{directory}/sbom.syft.json">Syft JSON</a> ·
     <a href="{directory}/vulnerabilities.json">Grype JSON</a></p>
  <details><summary>SBOM のパッケージ一覧</summary>
    {table(("パッケージ", "バージョン", "種別"), packages)}
  </details>
  <details><summary>脆弱性チェックの結果</summary>{findings}</details>
</section>
"""


def save_snapshot(site, incoming):
    line = os.environ["REPORT_LINE"]
    if line not in ("latest", "stable"):
        raise ValueError(f"Unknown report line: {line}")
    version = os.environ["REPORT_VERSION"]
    run_number = int(os.environ["GITHUB_RUN_NUMBER"])
    order = int(version.rsplit(".", 1)[-1]) if line == "stable" else run_number
    target = site / line
    metadata_path = target / "release.json"
    if metadata_path.exists():
        previous = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (order, run_number) < (previous["order"], previous["run_number"]):
            return
        shutil.rmtree(target)
    shutil.copytree(incoming, target)
    metadata = {
        "version": version,
        "order": order,
        "run_number": run_number,
        "sha": os.environ["REPORT_SHA"],
        "url": (
            f'{os.environ["GITHUB_SERVER_URL"]}/{os.environ["GITHUB_REPOSITORY"]}'
            f'/actions/runs/{os.environ["GITHUB_RUN_ID"]}'
        ),
    }
    metadata_path.write_text(json.dumps(metadata) + "\n", encoding="utf-8")


def render_line(site, line, name):
    metadata_path = site / line / "release.json"
    if not metadata_path.exists():
        return f'<section id="{line}"><h2>{name}</h2><p>レポートはまだ公開されていません。</p></section>'
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    version = metadata["version"] or "latest"
    images = (("latest", "ベース"), ("ruby", "Ruby"), ("rails", "Rails"), ("socat", "socat"))
    architectures = [
        (arch, f"{line}/{arch}")
        for arch in ("amd64", "arm64")
        if (site / line / arch).is_dir()
    ]
    # Reports published before multi-platform builds have no architecture directory.
    if not architectures:
        architectures = [("amd64", line)]
    sections = "".join(
        f'<details id="{line}-{arch}"{" open" if index == 0 else ""}>'
        f"<summary>linux/{arch}</summary>"
        + "".join(
            render_image(site, f"{path}/{directory}", image_name)
            for directory, image_name in images
        )
        + "</details>"
        for index, (arch, path) in enumerate(architectures)
    )
    return f"""
<section id="{line}">
  <h2>{name} · <code>{escape(version)}</code></h2>
  <p>コミット <code>{escape(metadata["sha"])}</code> ·
     <a href="{escape(metadata["url"])}">Actions 実行履歴</a></p>
  {sections}
</section>
"""


def main(site, incoming):
    save_snapshot(site, incoming)
    sections = render_line(site, "latest", "unstable") + render_line(site, "stable", "26.11 系")
    html = f"""<!doctype html>
<html lang="ja">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SBOM と脆弱性レポート</title>
<style>
  body {{ font: 1rem/1.6 system-ui, sans-serif; max-width: 64rem; margin: 2rem auto; padding: 0 1rem; }}
  section {{ margin: 2rem 0; }}
  details {{ margin: .75rem 0; overflow-x: auto; }}
  summary {{ cursor: pointer; }}
  table {{ border-collapse: collapse; margin: .5rem 0; }}
  th, td {{ text-align: left; padding: .35rem .65rem; border: 1px solid #aaa; }}
  code {{ overflow-wrap: anywhere; }}
</style>
<main>
<h1>SBOM と脆弱性レポート</h1>
<nav><a href="#latest">unstable</a> · <a href="#stable">26.11 系</a></nav>
{sections}
</main>
</html>
"""
    (site / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
