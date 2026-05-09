"""NiceGUI frontend for the PC GAMER expert build advisor."""

from __future__ import annotations

from nicegui import app as nicegui_app
from nicegui import ui

from core.explanation import explain_component_selection, format_fired_rules
from core.inference_engine import InferenceEngine
from core.working_memory import WorkingMemory
from services.build_profile import (
    estimate_usage_capability,
    infer_build_profile,
    top_component_comparisons,
)
from services.build_evaluator import evaluate_custom_build, format_price, total_price
from services.compatibility_checker import check_compatibility
from services.component_selector import ComponentSelector, merge_selection_facts
from utils.data_loader import load_components, load_rules


nicegui_app.add_static_files("/static", "static")
nicegui_app.add_static_files("/assets", "assets")


BUDGET_FACTS = {
    "Dưới 10 triệu": "budget_low",
    "10-15 triệu": "budget_medium",
    "15-25 triệu": "budget_upper_mid",
    "Trên 25 triệu": "budget_high",
}

PURPOSE_FACTS = {
    "Học tập/văn phòng": "purpose_office",
    "Lập trình": "purpose_coding",
    "Gaming": "purpose_gaming",
    "Đồ họa/render": "purpose_render",
    "AI/deep learning": "purpose_ai",
}

RESOLUTION_FACTS = {
    "Không chơi game": "resolution_none",
    "Full HD": "resolution_full_hd",
    "2K": "resolution_2k",
    "4K": "resolution_4k",
}

COMPONENT_IMAGES = {
    "CPU": "/assets/components/cpu.png",
    "GPU": "/assets/components/gpu.png",
    "RAM": "/assets/components/ram.png",
    "SSD": "/assets/components/ssd.png",
    "PSU": "/assets/components/psu.png",
    "Mainboard": "/assets/components/mainboard.png",
}

COMPONENT_GRADIENTS = {
    "CPU": "from-red-950 via-zinc-950 to-orange-900",
    "GPU": "from-indigo-950 via-zinc-950 to-fuchsia-900",
    "RAM": "from-emerald-950 via-zinc-950 to-cyan-900",
    "SSD": "from-sky-950 via-zinc-950 to-blue-900",
    "PSU": "from-amber-950 via-zinc-950 to-red-900",
    "Mainboard": "from-violet-950 via-zinc-950 to-slate-800",
}

LOGO_PATH = "/assets/logos/pc_gamer.png"
HERO_PC_IMAGE = "/assets/hero/gaming_pc.png"


def build_initial_facts(
    budget: str,
    purpose: str,
    resolution: str,
    upgrade: bool,
    power_saving: bool,
) -> dict[str, float]:
    facts = {
        BUDGET_FACTS[budget]: 1.0,
        PURPOSE_FACTS[purpose]: 1.0,
        RESOLUTION_FACTS[resolution]: 1.0,
    }
    facts["future_upgrade_yes" if upgrade else "future_upgrade_no"] = 1.0
    facts["power_saving_yes" if power_saving else "power_saving_no"] = 1.0
    return facts


def run_consultation(initial_facts: dict[str, float]) -> dict:
    components = load_components()
    rules = load_rules()

    working_memory = WorkingMemory(initial_facts)
    first_engine = InferenceEngine(rules, working_memory, phase="suy_luan_nhu_cau")
    first_result = first_engine.run()

    initial_selection = ComponentSelector(components).select(first_result["final_facts"])
    selected_ids = [component["id"] for component in initial_selection["configuration"].values()]
    for fact, cf in initial_selection["selection_facts"].items():
        working_memory.add_fact(
            fact,
            cf,
            source="component_selector",
            parents=selected_ids,
            explanation="Sinh fact kỹ thuật từ cấu hình tạm chọn để kiểm tra tương thích.",
        )

    merged_facts = merge_selection_facts(
        first_result["final_facts"],
        initial_selection["selection_facts"],
    )
    check_compatibility(initial_selection["configuration"], merged_facts, working_memory)

    second_engine = InferenceEngine(
        rules,
        working_memory,
        fired_rule_ids=first_engine.fired_rule_ids,
        phase="kiem_tra_tuong_thich",
    )
    second_result = second_engine.run()

    final_selection = ComponentSelector(components).select(second_result["final_facts"])
    selected_ids = [component["id"] for component in final_selection["configuration"].values()]
    for fact, cf in final_selection["selection_facts"].items():
        working_memory.add_fact(
            fact,
            cf,
            source="component_selector_final",
            parents=selected_ids,
            explanation="Sinh fact kỹ thuật từ cấu hình cuối sau khi đã xét tương thích.",
        )

    merged_facts = merge_selection_facts(
        second_result["final_facts"],
        final_selection["selection_facts"],
    )
    warnings = check_compatibility(final_selection["configuration"], merged_facts, working_memory)

    final_facts = working_memory.get_all_facts()
    build_profile = infer_build_profile(final_selection["configuration"], final_facts)
    working_memory.add_fact(
        build_profile["profile_fact"],
        0.9,
        source="build_profile",
        parents=list(final_selection["selection_facts"].keys()),
        explanation=f"Cấu hình cuối được phân loại là {build_profile['profile']}.",
    )

    final_facts = working_memory.get_all_facts()
    fact_provenance = working_memory.get_all_provenance()
    fired_rules = first_result["fired_rules"] + second_result["fired_rules"]

    return {
        **final_selection,
        "components": components,
        "input_facts": initial_facts,
        "final_facts": final_facts,
        "fact_provenance": fact_provenance,
        "warnings": warnings,
        "explanations": explain_component_selection(
            final_selection["configuration"],
            final_selection["component_scores"],
            fact_provenance,
            final_selection["rejected_components"],
        ),
        "build_profile": build_profile,
        "usage_capability": estimate_usage_capability(final_selection["configuration"], final_facts),
        "component_comparisons": top_component_comparisons(final_selection["component_scores"]),
        "fired_rules": fired_rules,
        "certainty_scores": {
            **first_result["certainty_scores"],
            **second_result["certainty_scores"],
        },
        "reasoning_trace": first_result["reasoning_trace"] + second_result["reasoning_trace"],
        "partial_matches": second_result["partial_matches"],
        "fired_rules_formatted": format_fired_rules(fired_rules),
    }


def flatten_component_scores(component_scores: dict[str, list[dict]]) -> list[dict]:
    return [
        {"Loại": component_type, **row}
        for component_type, scores in component_scores.items()
        for row in scores
    ]


def price_rows(configuration: dict[str, dict]) -> list[dict]:
    return [
        {
            "Bộ phận": component_type,
            "Linh kiện": component["name"],
            "Giá": format_price(float(component.get("price_million_vnd", 0))),
        }
        for component_type, component in configuration.items()
    ]


def build_reasoning_chains(result: dict) -> list[dict]:
    provenance = result.get("fact_provenance", {})
    configuration = result.get("configuration", {})
    rows = []

    def trace_fact(fact: str, depth: int = 0) -> list[str]:
        if depth > 5:
            return [fact]
        info = provenance.get(fact)
        if not info:
            return [fact]
        parents = info.get("parents", [])
        if not parents:
            return [fact]
        chains = []
        for parent in parents:
            for parent_chain in trace_fact(parent, depth + 1):
                chains.append(f"{parent_chain} → {fact}")
        return chains or [fact]

    for component_type, component in configuration.items():
        fact = f"recommend_{component['id']}"
        rows.append(
            {
                "Bộ phận": component_type,
                "Linh kiện": component["name"],
                "Fact kết luận": fact,
                "Chuỗi suy luận": "\n".join(trace_fact(fact)),
            }
        )

    for fact in ("build_compatibility_passed", "compatible_ai_cuda", "build_has_hard_conflict"):
        if fact in provenance:
            rows.append(
                {
                    "Bộ phận": "Tương thích",
                    "Linh kiện": fact,
                    "Fact kết luận": fact,
                    "Chuỗi suy luận": "\n".join(trace_fact(fact)),
                }
            )

    return rows


def kpi_card(title: str, value: str, icon: str) -> None:
    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 hover-lift"):
        ui.label(icon).classes("text-xs font-black tracking-widest text-cyan-300")
        ui.label(value).classes("text-3xl font-black mt-1")
        ui.label(title).classes("text-slate-200 text-sm")


def component_card(component_type: str, component: dict) -> None:
    confidence = component.get("confidence", 0)
    score_percent = min(confidence * 100 if confidence <= 1 else confidence, 100)
    image_path = COMPONENT_IMAGES.get(component_type, COMPONENT_IMAGES["CPU"])
    gradient = COMPONENT_GRADIENTS.get(component_type, "from-slate-950 to-slate-800")
    price = component.get("price_million_vnd")

    with ui.card().classes(
        f"""
        cyber-product-card relative overflow-hidden text-white rounded-[1.75rem]
        border border-cyan-300/20 p-0 w-full bg-gradient-to-br {gradient}
        hover-lift transition-all duration-200
        """
    ):
        ui.element("div").classes("absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-cyan-300 via-fuchsia-400 to-red-500")
        with ui.row().classes("w-full items-center gap-5 p-5"):
            with ui.element("div").classes("w-32 h-32 rounded-3xl bg-white/12 flex items-center justify-center p-3 ring-1 ring-white/10"):
                ui.image(image_path).classes("max-w-full max-h-full object-contain")

            with ui.column().classes("flex-1 gap-1"):
                ui.label(component_type).classes("text-xs font-black uppercase tracking-widest text-cyan-200")
                ui.label(component["name"]).classes("text-2xl font-black leading-tight text-shadow")
                ui.label(component.get("notes", "Không có ghi chú.")).classes("text-sm text-slate-100")

                with ui.row().classes("gap-2 mt-2"):
                    ui.label("Đề xuất").classes("bg-cyan-300 text-slate-950 rounded-full px-3 py-1 text-xs font-black")
                    ui.label(f"Tier: {component.get('tier', 'unknown')}").classes("bg-black/35 rounded-full px-3 py-1 text-xs font-bold")
                    if price is not None:
                        ui.label(format_price(float(price))).classes("bg-black/35 rounded-full px-3 py-1 text-xs font-bold")

            with ui.column().classes("items-end gap-2"):
                ui.label(f"{score_percent:.0f}%").classes("text-3xl font-black bg-white/15 rounded-2xl px-4 py-2")
                ui.label("độ phù hợp").classes("text-xs font-bold text-white/75")

        with ui.element("div").classes("px-5 pb-5"):
            ui.linear_progress(score_percent / 100).classes("rounded-full h-3 bg-white/20")


def render_warnings(warnings: list[str]) -> None:
    if warnings:
        with ui.card().classes("bg-amber-500/10 text-amber-100 rounded-3xl border border-amber-400/30 p-5 w-full backdrop-blur-xl"):
            ui.label("Cần lưu ý").classes("text-lg font-black")
            for warning in warnings:
                ui.label(f"- {warning}")
    else:
        with ui.card().classes("bg-emerald-500/10 text-emerald-100 rounded-3xl border border-emerald-400/30 p-5 w-full backdrop-blur-xl"):
            ui.label("Cấu hình ổn định").classes("text-lg font-black")
            ui.label("Không phát hiện xung đột nghiêm trọng giữa CPU, mainboard, RAM, GPU và PSU.")


def render_price_table(configuration: dict[str, dict]) -> None:
    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
        with ui.row().classes("w-full items-center justify-between"):
            ui.label("Chi phí linh kiện").classes("text-xl font-black")
            ui.label(format_price(total_price(configuration))).classes("text-2xl font-black text-cyan-300")
        ui.table(
            columns=[
                {"name": "Bộ phận", "label": "Bộ phận", "field": "Bộ phận"},
                {"name": "Linh kiện", "label": "Linh kiện", "field": "Linh kiện"},
                {"name": "Giá", "label": "Giá", "field": "Giá"},
            ],
            rows=price_rows(configuration),
            pagination=10,
        ).classes("w-full mt-3")


def render_build_profile(result: dict) -> None:
    profile = result["build_profile"]
    with ui.card().classes("cyber-spotlight text-white rounded-[2rem] p-7 w-full"):
        ui.label("Dòng cấu hình đề xuất").classes("text-xs font-black tracking-widest text-cyan-200")
        ui.label(profile["profile"]).classes("text-4xl font-black mt-1")
        ui.label(profile["recommended_usage"]).classes("text-slate-100 text-base mt-2")
        with ui.row().classes("gap-3 mt-5"):
            ui.label(f"Tải ước tính: {profile['estimated_power_watt']}W").classes("bg-black/30 rounded-full px-4 py-2 text-sm font-bold")
            ui.label("Dễ nâng cấp" if profile["upgrade_friendly"] else "Tối ưu chi phí").classes("bg-black/30 rounded-full px-4 py-2 text-sm font-bold")


def render_usage_capability(result: dict) -> None:
    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
        ui.label("Khả năng sử dụng thực tế").classes("text-xl font-black")
        with ui.grid(columns=3).classes("w-full gap-3 mt-4 usage-grid"):
            for item in result["usage_capability"]:
                with ui.element("div").classes("rounded-2xl bg-black/30 border border-white/10 p-4"):
                    ui.label(item["usage"]).classes("text-slate-300 text-sm")
                    ui.label(item["capability"]).classes("text-lg font-black text-white")


def render_component_comparison(result: dict) -> None:
    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
        ui.label("So sánh linh kiện nổi bật").classes("text-xl font-black")
        ui.label("Các lựa chọn được xếp hạng theo độ phù hợp, ngân sách và tương thích hệ thống.").classes("text-slate-300")
        for component_type, rows in result["component_comparisons"].items():
            with ui.expansion(component_type).classes("bg-white/8 text-white rounded-2xl mt-3 border border-white/10"):
                for row in rows:
                    selected_class = "text-cyan-200" if row["status"] == "Selected" else "text-slate-200"
                    with ui.row().classes("w-full items-start justify-between gap-4 py-2"):
                        with ui.column().classes("gap-1"):
                            ui.label(row["name"]).classes(f"font-black {selected_class}")
                            ui.label(row["notes"]).classes("text-slate-300 text-sm")
                        ui.label(f"{row['score'] * 100:.0f}% · {row['status']}").classes("bg-black/30 rounded-full px-3 py-1 text-sm font-bold")


def render_explanations(result: dict) -> None:
    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
        ui.label("Vì sao cấu hình này phù hợp?").classes("text-xl font-black mb-3")
        for component_type, notes in result["explanations"].items():
            with ui.expansion(component_type).classes("bg-white/8 text-white rounded-2xl mb-2 border border-white/10"):
                for note in notes:
                    ui.label(f"- {note}").classes("text-slate-200")


def render_custom_evaluation(container, configuration: dict[str, dict], facts: dict[str, float]) -> None:
    evaluation = evaluate_custom_build(configuration, facts)
    with container:
        with ui.row().classes("w-full gap-4"):
            kpi_card("Đánh giá cấu hình đã chỉnh", evaluation["verdict"], "KẾT QUẢ")
            kpi_card("Độ phù hợp", f"{evaluation['score'] * 100:.1f}%", "ĐIỂM")
            kpi_card("Tổng chi phí", format_price(evaluation["total_price"]), "GIÁ")

        with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
            ui.label(evaluation["summary"]).classes("text-lg font-bold")
            if evaluation["positives"]:
                ui.label("Điểm ổn").classes("text-base font-black mt-4 text-emerald-300")
                for item in evaluation["positives"]:
                    ui.label(f"- {item}").classes("text-slate-200")
            if evaluation["issues"]:
                ui.label("Điểm chưa ổn").classes("text-base font-black mt-4 text-amber-300")
                for item in evaluation["issues"]:
                    ui.label(f"- {item}").classes("text-slate-200")
            if evaluation["suggestions"]:
                ui.label("Gợi ý chỉnh lại").classes("text-base font-black mt-4 text-sky-300")
                for item in evaluation["suggestions"]:
                    ui.label(f"- {item}").classes("text-slate-200")

        render_price_table(configuration)


def render_customizer(result: dict) -> None:
    components = result["components"]
    recommended_configuration = result["configuration"]
    facts = result["final_facts"]
    selectors = {}
    lookup: dict[str, dict[str, dict]] = {}

    with ui.card().classes("cyber-panel text-white rounded-3xl p-5 w-full"):
        ui.label("Tùy chỉnh cấu hình").classes("text-xl font-black")
        ui.label("Bạn có thể đổi từng linh kiện. Hệ thống sẽ kiểm tra lại độ tương thích, mức giá và độ phù hợp với nhu cầu đã chọn.").classes("text-slate-300")

        evaluation_area = ui.column().classes("w-full gap-4 mt-4")

        with ui.grid(columns=3).classes("w-full gap-4 mt-4 custom-grid"):
            for component_type, items in components.items():
                label_to_component = {
                    f"{item['name']} - {format_price(float(item.get('price_million_vnd', 0)))}": item
                    for item in items
                }
                lookup[component_type] = label_to_component
                selected = recommended_configuration.get(component_type, {})
                selected_label = next(
                    (label for label, item in label_to_component.items() if item["id"] == selected.get("id")),
                    next(iter(label_to_component)),
                )
                selectors[component_type] = ui.select(
                    list(label_to_component.keys()),
                    value=selected_label,
                    label=component_type,
                ).classes("w-full")

        def current_configuration() -> dict[str, dict]:
            return {
                component_type: lookup[component_type][selector.value]
                for component_type, selector in selectors.items()
            }

        def evaluate_current_build() -> None:
            evaluation_area.clear()
            render_custom_evaluation(evaluation_area, current_configuration(), facts)

        def reset_to_recommended_build() -> None:
            for component_type, selector in selectors.items():
                selected = recommended_configuration.get(component_type, {})
                selector.value = next(
                    (label for label, item in lookup[component_type].items() if item["id"] == selected.get("id")),
                    selector.value,
                )
            evaluate_current_build()

        with ui.row().classes("gap-3 mt-4"):
            ui.button("Đánh giá cấu hình đã chỉnh", on_click=evaluate_current_build).classes("bg-cyan-300 text-slate-950 font-black rounded-xl")
            ui.button("Quay về cấu hình đề xuất", on_click=reset_to_recommended_build).classes("bg-white/15 text-white font-bold rounded-xl")

        evaluate_current_build()


def render_table(rows: list[dict], empty_message: str) -> None:
    if not rows:
        ui.label(empty_message).classes("text-green-300")
        return
    ui.table(
        columns=[{"name": key, "label": key, "field": key} for key in rows[0].keys()],
        rows=rows,
        pagination=10,
    ).classes("w-full")


def render_expert_details(result: dict) -> None:
    with ui.tabs().classes("w-full") as tabs:
        memory_tab = ui.tab("Bộ nhớ làm việc")
        rules_tab = ui.tab("Luật đã kích hoạt")
        chains_tab = ui.tab("Chuỗi suy luận")
        scores_tab = ui.tab("Điểm linh kiện")
        rejected_tab = ui.tab("Linh kiện bị loại")
        compatibility_tab = ui.tab("Tương thích")

    with ui.tab_panels(tabs, value=memory_tab).classes("w-full bg-slate-950 text-white rounded-2xl"):
        with ui.tab_panel(memory_tab):
            ui.label("Bộ nhớ làm việc").classes("text-xl font-bold")
            ui.json_editor({"content": {"json": result["final_facts"]}}).classes("h-96")
            ui.label("Nguồn gốc fact").classes("text-xl font-bold mt-4")
            ui.json_editor({"content": {"json": result["fact_provenance"]}}).classes("h-96")
        with ui.tab_panel(rules_tab):
            ui.label("Luật đã kích hoạt").classes("text-xl font-bold")
            render_table(result["fired_rules_formatted"], "Không có luật nào được kích hoạt.")
            ui.label("Dấu vết suy luận").classes("text-xl font-bold mt-4")
            ui.json_editor({"content": {"json": result["reasoning_trace"]}}).classes("h-96")
        with ui.tab_panel(chains_tab):
            ui.label("Chuỗi suy luận").classes("text-xl font-bold")
            render_table(build_reasoning_chains(result), "Không có chuỗi suy luận.")
        with ui.tab_panel(scores_tab):
            ui.label("Bảng điểm linh kiện").classes("text-xl font-bold")
            render_table(flatten_component_scores(result["component_scores"]), "Không có dữ liệu điểm.")
        with ui.tab_panel(rejected_tab):
            ui.label("Linh kiện bị loại").classes("text-xl font-bold")
            render_table(result["rejected_components"], "Không có linh kiện bị loại.")
        with ui.tab_panel(compatibility_tab):
            ui.label("Phân tích tương thích").classes("text-xl font-bold")
            render_warnings(result["warnings"])
            ui.label("Fact kỹ thuật").classes("text-xl font-bold mt-4")
            ui.json_editor({"content": {"json": result["selection_facts"]}}).classes("h-96")


def render_hero() -> None:
    with ui.card().classes("hero-cyber relative overflow-hidden text-white rounded-[2.25rem] p-10 w-full"):
        ui.element("div").classes("absolute inset-0 hero-grid opacity-40")
        with ui.row().classes("relative z-10 w-full items-center justify-between gap-8"):
            with ui.column().classes("gap-4 max-w-4xl"):
                with ui.row().classes("items-center gap-4"):
                    ui.image(LOGO_PATH).classes("h-16 w-auto logo-glow")
                    with ui.column().classes("gap-0"):
                        ui.label("PC GAMER").classes("text-xl font-black tracking-[0.32em] text-cyan-200")
                        ui.label("Build smarter. Play harder.").classes("text-sm font-bold text-fuchsia-200")
                ui.label("Kiến tạo cỗ máy chiến thắng của bạn").classes("text-6xl font-black leading-tight text-shadow hero-title")
                ui.label("Chọn ngân sách, nhu cầu và độ phân giải. PC GAMER sẽ đề xuất cấu hình cân bằng giữa hiệu năng, độ ổn định, giá tiền và khả năng nâng cấp.").classes("text-slate-100 text-xl leading-relaxed max-w-4xl")
                with ui.row().classes("gap-3 mt-2"):
                    ui.label("Gaming").classes("cyber-chip")
                    ui.label("Creator").classes("cyber-chip")
                    ui.label("AI").classes("cyber-chip")
                    ui.label("Workstation").classes("cyber-chip-active")

            with ui.element("div").classes("hidden xl:flex hero-rig-card"):
                ui.image(HERO_PC_IMAGE).classes("hero-product-img")
                ui.label("NEXT-GEN BUILD ADVISOR").classes("text-xs font-black tracking-[0.24em] text-cyan-200")
                ui.label("Hiệu năng phù hợp. Linh kiện tương thích. Giá tiền rõ ràng.").classes("text-2xl font-black mt-3")
                ui.label("Tối ưu cho gaming, học tập, lập trình, đồ họa và AI cá nhân.").classes("text-slate-200 mt-2")


def inject_styles() -> None:
    ui.add_head_html(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=Orbitron:wght@700;800;900&family=Rajdhani:wght@600;700&display=swap" rel="stylesheet">
        <style>
        :root { --cyan: #06B6D4; --purple: #8B5CF6; --pink: #EC4899; --red: #EF4444; }
        html, body, #app { min-height: 100%; }
        body {
            background: #070b16;
            color: #f8fafc;
            font-family: Inter, system-ui, sans-serif;
            background-image:
                linear-gradient(rgba(5,8,20,0.82), rgba(5,8,20,0.96)),
                url('/assets/backgrounds/cyber_bg.jpg'),
                radial-gradient(circle at 12% 8%, rgba(6, 182, 212, 0.24), transparent 28%),
                radial-gradient(circle at 82% 12%, rgba(236, 72, 153, 0.22), transparent 28%),
                linear-gradient(135deg, #050814 0%, #070b16 42%, #13091f 100%);
            background-size: cover, cover, auto, auto, auto;
            background-position: center;
            background-attachment: fixed;
        }
        body::before {
            content: "";
            position: fixed;
            inset: 0;
            pointer-events: none;
            background-image:
                url('/assets/textures/noise.png'),
                linear-gradient(rgba(6, 182, 212, 0.06) 1px, transparent 1px),
                linear-gradient(90deg, rgba(236, 72, 153, 0.05) 1px, transparent 1px);
            background-size: 280px 280px, 48px 48px, 48px 48px;
            opacity: 0.78;
            z-index: 0;
        }
        h1, h2, h3, .hero-title { font-family: Orbitron, Inter, sans-serif; }
        .cyber-shell { position: relative; z-index: 1; }
        .cyber-panel {
            background: linear-gradient(145deg, rgba(15,23,42,0.94), rgba(15,23,42,0.70));
            border: 1px solid rgba(103, 232, 249, 0.20);
            box-shadow: 0 24px 70px rgba(0,0,0,0.42), inset 0 1px 0 rgba(255,255,255,0.08);
            backdrop-filter: blur(18px);
        }
        .cyber-product-card { box-shadow: 0 24px 70px rgba(0,0,0,0.46), 0 0 34px rgba(6,182,212,0.10); }
        .cyber-product-card::after {
            content: ""; position: absolute; inset: 0; pointer-events: none;
            background: linear-gradient(120deg, transparent, rgba(255,255,255,0.12), transparent);
            transform: translateX(-120%); transition: transform 0.65s ease;
        }
        .cyber-product-card:hover::after { transform: translateX(120%); }
        .hover-lift { transition: transform .22s ease, box-shadow .22s ease, border-color .22s ease; }
        .hover-lift:hover { transform: translateY(-4px); box-shadow: 0 30px 90px rgba(6, 182, 212, 0.18), 0 0 0 1px rgba(103,232,249,0.30); }
        .hero-cyber {
            background:
                linear-gradient(90deg, rgba(5,8,20,0.98), rgba(15,23,42,0.88) 48%, rgba(88,28,135,0.74)),
                url('/assets/backgrounds/gaming_room.jpg');
            background-size: cover; background-position: center;
            border: 1px solid rgba(103,232,249,0.26);
            box-shadow: 0 36px 110px rgba(0,0,0,0.56), 0 0 70px rgba(6,182,212,0.14);
        }
        .hero-grid {
            background-image: linear-gradient(rgba(103,232,249,0.10) 1px, transparent 1px), linear-gradient(90deg, rgba(236,72,153,0.08) 1px, transparent 1px);
            background-size: 34px 34px;
        }
        .hero-rig-card {
            width: 380px; min-height: 390px; padding: 22px; border-radius: 30px;
            background: rgba(2,6,23,0.76); border: 1px solid rgba(103,232,249,0.26);
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.10), 0 0 44px rgba(236,72,153,0.18);
            flex-direction: column;
        }
        .hero-product-img { width: 100%; height: 230px; object-fit: cover; border-radius: 24px; border: 1px solid rgba(103,232,249,0.18); box-shadow: 0 0 34px rgba(6,182,212,0.22); }
        .cyber-spotlight {
            background: linear-gradient(135deg, rgba(6,182,212,0.24), rgba(236,72,153,0.16)), rgba(15,23,42,0.88);
            border: 1px solid rgba(103,232,249,0.26);
            box-shadow: 0 28px 80px rgba(0,0,0,0.44), 0 0 55px rgba(139,92,246,0.16);
            backdrop-filter: blur(18px);
        }
        .cyber-chip, .cyber-chip-active { border-radius: 999px; padding: 10px 16px; font-weight: 900; letter-spacing: 0.02em; font-family: Rajdhani, Inter, sans-serif; }
        .cyber-chip { background: rgba(255,255,255,0.12); border: 1px solid rgba(255,255,255,0.16); color: #f8fafc; }
        .cyber-chip-active { background: linear-gradient(90deg, #06B6D4, #EC4899); color: #020617; box-shadow: 0 0 26px rgba(6,182,212,0.35); }
        .logo-glow { filter: drop-shadow(0 0 18px rgba(6, 182, 212, 0.45)); }
        .text-shadow { text-shadow: 0 0 24px rgba(6, 182, 212, 0.24), 0 3px 16px rgba(0,0,0,0.46); }
        .q-field__label, .q-field__native, .q-field__input, .q-checkbox__label { color: #f8fafc !important; }
        .q-field__control, .q-field__marginal { color: #cbd5e1 !important; }
        .q-field__control::before { border-color: rgba(255, 255, 255, 0.28) !important; }
        .q-menu { background: #0f172a !important; color: #f8fafc !important; border: 1px solid rgba(103,232,249,0.20); }
        .q-item { color: #f8fafc !important; }
        .q-item--active { background: rgba(103, 232, 249, 0.22) !important; }
        .q-table, .q-table__container { background: transparent !important; color: #f8fafc !important; }
        .q-card { background: transparent; }
        .q-checkbox__bg { border-color: rgba(103, 232, 249, 0.55) !important; }
        .q-checkbox__inner--truthy .q-checkbox__bg { background: #06B6D4 !important; }
        .fade-in { animation: fadeInUp 0.45s ease both; }
        @keyframes fadeInUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
        @media (max-width: 1100px) {
            .cyber-shell { flex-direction: column; }
            .cyber-shell > .q-column:first-child { width: 100% !important; min-height: auto !important; }
            .usage-grid, .custom-grid { grid-template-columns: 1fr !important; }
        }
        </style>
        """
    )


@ui.page("/")
def main_page() -> None:
    inject_styles()

    with ui.row().classes("cyber-shell w-full min-h-screen text-white"):
        with ui.column().classes("w-80 cyber-panel p-6 border-r border-cyan-300/10 min-h-screen"):
            with ui.row().classes("items-center gap-3"):
                ui.image(LOGO_PATH).classes("w-16 h-auto logo-glow")
                with ui.column().classes("gap-0"):
                    ui.label("PC GAMER").classes("text-2xl font-black tracking-widest text-white")
                    ui.label("Build smarter. Play harder.").classes("text-cyan-200 text-xs font-bold")
            ui.label("Tùy chỉnh cấu hình theo nhu cầu thực tế").classes("text-slate-200 text-sm mt-3")
            ui.separator().classes("my-4")

            budget_select = ui.select(list(BUDGET_FACTS.keys()), value="15-25 triệu", label="Ngân sách").classes("w-full")
            purpose_select = ui.select(list(PURPOSE_FACTS.keys()), value="Gaming", label="Nhu cầu chính").classes("w-full")
            resolution_select = ui.select(list(RESOLUTION_FACTS.keys()), value="Full HD", label="Độ phân giải gaming").classes("w-full")
            upgrade_checkbox = ui.checkbox("Cần nâng cấp về sau", value=True)
            power_checkbox = ui.checkbox("Ưu tiên tiết kiệm điện", value=False)
            detail_checkbox = ui.checkbox("Hiển thị chi tiết hệ chuyên gia", value=False)
            ui.separator().classes("my-4")

            def consult() -> None:
                output_area.clear()
                output_area.classes(remove="hidden")
                with output_area:
                    with ui.card().classes("bg-white/8 text-white rounded-3xl border border-white/10 p-6 w-full"):
                        ui.spinner(size="lg", color="cyan")
                        ui.label("Đang phân tích nhu cầu, kiểm tra tương thích và cân đối ngân sách...").classes("text-slate-200 mt-2")

                def finish_consultation() -> None:
                    try:
                        initial_facts = build_initial_facts(
                            budget_select.value,
                            purpose_select.value,
                            resolution_select.value,
                            upgrade_checkbox.value,
                            power_checkbox.value,
                        )
                        result = run_consultation(initial_facts)
                        output_area.clear()
                        render_result(output_area, result, detail_checkbox.value)
                        ui.notify("Tư vấn cấu hình thành công", type="positive")
                    except (FileNotFoundError, ValueError, KeyError) as exc:
                        output_area.clear()
                        ui.notify(str(exc), type="negative")

                ui.timer(0.25, finish_consultation, once=True)

            ui.button("Xem cấu hình phù hợp", on_click=consult).classes("w-full bg-cyan-300 text-slate-950 font-black rounded-xl")

        with ui.column().classes("flex-1 p-8 gap-6"):
            with ui.row().classes("w-full items-center justify-between cyber-panel rounded-[1.5rem] px-6 py-4"):
                with ui.row().classes("items-center gap-3"):
                    ui.image(LOGO_PATH).classes("h-10 w-auto logo-glow")
                    ui.label("PC GAMER").classes("font-black tracking-[0.24em] text-cyan-100")
                with ui.row().classes("hidden md:flex gap-5 text-sm font-bold text-slate-300"):
                    ui.label("Gaming")
                    ui.label("Sáng tạo nội dung")
                    ui.label("AI Workstation")
                    ui.label("Kiểm tra tương thích")
                ui.label("Build smarter. Play harder.").classes("hidden lg:block text-fuchsia-200 font-bold")

            render_hero()
            ui.label("Bắt đầu bằng vài thông tin cơ bản ở bên trái.").classes("text-slate-300")
            output_area = ui.column().classes("hidden w-full gap-6")


def render_result(container, result: dict, show_details: bool) -> None:
    with container.classes("fade-in"):
        with ui.row().classes("w-full gap-4"):
            kpi_card("Hiệu năng tổng thể", f"{result['overall_score'] * 100:.1f}%", "HIỆU NĂNG")
            kpi_card("Chi phí dự kiến", format_price(total_price(result["configuration"])), "NGÂN SÁCH")
            kpi_card("Khả năng nâng cấp", "Tốt" if result["build_profile"]["upgrade_friendly"] else "Cơ bản", "NÂNG CẤP")
            kpi_card("Độ ổn định hệ thống", "Ổn định" if not result.get("warnings") else "Cần xem lại", "TƯƠNG THÍCH")

        with ui.row().classes("w-full gap-6 items-start"):
            with ui.column().classes("w-2/3 gap-4"):
                ui.label("Cấu hình đề xuất").classes("text-2xl font-black")
                for component_type, component in result["configuration"].items():
                    component_card(component_type, component)
            with ui.column().classes("w-1/3 gap-4"):
                ui.label("Tình trạng cấu hình").classes("text-2xl font-black")
                render_warnings(result["warnings"])

        render_build_profile(result)
        render_usage_capability(result)
        render_price_table(result["configuration"])
        render_component_comparison(result)
        render_customizer(result)
        render_explanations(result)

        if show_details:
            ui.label("Chi tiết suy luận").classes("text-2xl font-black mt-4")
            render_expert_details(result)


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="PC GAMER",
        favicon="🖥️",
        reload=False,
    )
