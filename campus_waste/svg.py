from __future__ import annotations

from pathlib import Path

from .models import CampusModel, RoutePlan


def write_svg(path: str | Path, model: CampusModel, route: RoutePlan | None = None) -> None:
    route_edges = set()
    if route:
        route_edges = {tuple(sorted(pair)) for pair in zip(route.path, route.path[1:])}
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="620" viewBox="0 0 820 620">',
        '<rect width="100%" height="100%" fill="#f7f3ea"/>',
        '<text x="24" y="36" font-family="Arial" font-size="22" fill="#1f2933">IMU North Campus Waste Topology</text>',
    ]
    for edge in model.graph.edges:
        a = model.graph.nodes[edge.a]
        b = model.graph.nodes[edge.b]
        color = "#c2410c" if tuple(sorted((edge.a, edge.b))) in route_edges else "#9aa5b1"
        width = "5" if color == "#c2410c" else "2"
        lines.append(f'<line x1="{a.x}" y1="{a.y}" x2="{b.x}" y2="{b.y}" stroke="{color}" stroke-width="{width}"/>')
    for node in model.graph.nodes.values():
        fill = "#166534" if node.id == model.consolidation_node else "#1d4ed8"
        lines.append(f'<circle cx="{node.x}" cy="{node.y}" r="8" fill="{fill}"/>')
        lines.append(f'<text x="{node.x + 10}" y="{node.y - 10}" font-family="Arial" font-size="12" fill="#111827">{node.label}</text>')
    lines.append('</svg>')
    Path(path).write_text("\n".join(lines), encoding="utf-8")


def write_bar_chart(path: str | Path, title: str, values: dict[str, float], color: str = "#2563eb") -> None:
    width = 860
    height = 440
    margin = 60
    bar_gap = 20
    keys = list(values)
    max_value = max(values.values(), default=1.0) or 1.0
    chart_width = width - 2 * margin
    bar_width = max(30, int((chart_width - bar_gap * max(0, len(keys) - 1)) / max(1, len(keys))))
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#f8fafc"/>',
        f'<text x="{margin}" y="36" font-family="Arial" font-size="22" fill="#0f172a">{title}</text>',
        f'<line x1="{margin}" y1="{height - margin}" x2="{width - margin}" y2="{height - margin}" stroke="#475569" stroke-width="2"/>',
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height - margin}" stroke="#475569" stroke-width="2"/>',
    ]
    for index, key in enumerate(keys):
        value = values[key]
        usable_height = height - 2 * margin
        bar_height = 0 if max_value == 0 else (value / max_value) * (usable_height - 10)
        x = margin + index * (bar_width + bar_gap)
        y = height - margin - bar_height
        lines.append(f'<rect x="{x}" y="{y}" width="{bar_width}" height="{bar_height}" fill="{color}" rx="6"/>')
        lines.append(f'<text x="{x + bar_width / 2}" y="{height - margin + 20}" text-anchor="middle" font-family="Arial" font-size="12" fill="#0f172a">{key}</text>')
        lines.append(f'<text x="{x + bar_width / 2}" y="{y - 8}" text-anchor="middle" font-family="Arial" font-size="12" fill="#0f172a">{value}</text>')
    lines.append('</svg>')
    Path(path).write_text("\n".join(lines), encoding="utf-8")
