# PC Expert System

Rule-based expert system for recommending PC configurations based on user needs.

The project uses Python and NiceGUI. It does not use machine learning or external datasets. All knowledge is stored in JSON rules and component data.

## Features

- NiceGUI PC builder interface with a dark ecommerce-style layout.
- Rule-based inference engine with forward chaining.
- Certainty Factor reasoning.
- Rule priority and one-time rule firing.
- Two-pass reasoning:
  1. infer needs and component recommendation facts,
  2. generate compatibility facts and infer final compatibility conclusions.
- Component scoring with budget, purpose, compatibility and CF.
- Custom build editor for replacing CPU, GPU, RAM, SSD, PSU and mainboard.
- Build evaluator for compatibility, budget balance and workload suitability.
- Fact provenance and reasoning chains.
- Fired rules, reasoning trace, component scores and rejected components.

## Architecture

```text
User inputs
  -> initial facts
  -> Working Memory
  -> Inference Engine pass 1
  -> recommend_* facts
  -> Component Selector
  -> compatibility facts
  -> Inference Engine pass 2
  -> final facts
  -> final component scoring
  -> explanation + UI
```

## Refactored Project Layout

The project keeps the original working modules for compatibility, and also adds a cleaner production-style structure:

- `assets/`: logos, cyber backgrounds, hero images, component images and textures.
- `data/components/`: split component knowledge by category.
- `data/rules/`: split rule base by concern such as CPU, GPU, PSU, compatibility and warnings.
- `core/knowledge_base/`: robust JSON loaders with legacy fallback.
- `core/inference/`, `core/memory/`, `core/explanation/`: reasoning-oriented module boundaries.
- `services/recommendation/`, `services/compatibility/`, `services/evaluation/`, `services/customization/`: service boundaries for scoring, compatibility and custom build evaluation.
- `ui/`: reusable UI constants, style files and layout/component placeholders for future expansion.

## Knowledge Base

- `data/components.json` and `data/components/*.json`: sample PC components with technical attributes such as socket, RAM type, wattage, required PSU, VRAM, CUDA support and estimated price.
- `data/rules.json` and `data/rules/*.json`: IF-THEN production rules with priority, Certainty Factor and explanations.

Recommendation is inferred through facts such as:

```text
recommend_gpu_rtx4060
recommend_cpu_ryzen5_7600
recommend_ram_32gb_ddr5
recommend_psu_650w_gold
recommend_mb_b650_ddr5
```

The app does not hardcode logic like `if gaming: return RTX4060`.

## Core Modules

- `core/working_memory.py`: stores facts, CF values and provenance.
- `core/inference_engine.py`: forward chaining, priority ordering, reasoning trace and partial matches.
- `core/certainty_factor.py`: CF propagation and positive CF combination.
- `core/explanation.py`: explanations for selected and rejected components.

## Services

- `services/component_selector.py`: ranks all components using weighted scoring.
- `services/compatibility_checker.py`: checks socket, RAM type, PSU wattage, CUDA, VRAM and RAM capacity.
- `services/build_evaluator.py`: evaluates a user-customized build.
- `services/build_profile.py`: generates build type, usage capability and component comparisons.

## Component Scoring

```text
weighted_score =
  reasoning_cf * 0.35
+ compatibility_score * 0.30
+ workload_match * 0.20
+ budget_match * 0.15
```

The selector also handles:

- rejection facts,
- CUDA preference,
- VRAM requirement,
- PSU requirement,
- socket matching,
- RAM type matching,
- power saving preference.

## Compatibility Reasoning

The checker adds facts back into Working Memory:

```text
compatible_socket
compatible_ram_type
sufficient_psu
selected_cuda_gpu
incompatible_socket
incompatible_ram
insufficient_psu
no_cuda_support
```

These facts can trigger second-pass rules such as:

```text
insufficient_psu -> build_has_hard_conflict
incompatible_socket -> build_has_hard_conflict
compatible_socket + compatible_ram_type + sufficient_psu -> build_compatibility_passed
```

## Run

```powershell
cd pc_expert_system
pip install -r requirements.txt
python app.py
```

Open:

```text
http://localhost:8080
```

## Verification

```powershell
python -m json.tool data/components.json
python -m json.tool data/rules.json
python -m py_compile app.py
python -m pytest -q
```

## Tests

The test suite covers:

- Certainty Factor calculations.
- Working Memory.
- Forward chaining.
- Multi-step inference.
- Second-pass reasoning.
- Component selection and rejection.
- Compatibility checker.
- Custom build evaluator.
- Build profile and usage capability.
