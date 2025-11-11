# VirtualHome LLM Project

## Overview
The **VirtualHome LLM Project** is a hybrid AI system that bridges **symbolic planning (PDDL)** and **large language models (LLMs)** for intelligent task execution in simulated household environments. It integrates **VirtualHome**, **Pyperplan**, and **unified-planning** with an LLM to convert natural language instructions into executable plans, evaluate them, and visualize agent behavior in 3D.

The framework demonstrates how LLMs can enhance classical planning by:
- Translating free-text task descriptions into PDDL goals.
- Refining and extending symbolic domains.
- Filtering irrelevant objects to simplify planning.
- Producing VirtualHome-compatible action scripts for simulation.

This project was developed as part of the *Cognitive Robotics Project (Spring 2025)* by Tal Schul, Gil Caplan, and Ido Beigelman.

---

## Project Goals
The system aims to combine:
- **Symbolic reasoning** for structured, logical task planning.
- **LLM-based interpretation** for flexible understanding of natural language and commonsense reasoning.

By integrating these components, the project enables robots to interpret vague or underspecified instructions and execute them in the **VirtualHome Unity simulator**, supporting a wide range of household tasks such as *“put groceries in the fridge”* or *“go to sleep.”*

---

## Core Components
1. **PDDL Domain and Problem Representation**  
   Defines actions, objects, and predicates for VirtualHome environments (movement, manipulation, interaction, posture control).

2. **LLM-Assisted Domain Refinement**  
   Expands or adjusts PDDL schemas for new tasks not covered by the baseline domain.

3. **Scene Graph Conversion**  
   Converts VirtualHome environment graphs into PDDL problem files representing the initial state.

4. **LLM-Based Object Filtering**  
   Automatically identifies task-relevant objects, reducing nodes by up to 5x and edges by up to 15x without loss of necessary entities.

5. **Natural Language to Goal Translation**  
   Converts task descriptions into formal PDDL goals and assigns object-specific constraints.

6. **PDDL Solving and Plan Generation**  
   Uses **Pyperplan** or **Fast Downward** to compute valid plans that satisfy generated goals.

7. **Script Conversion and Simulation**  
   Converts PDDL plans into VirtualHome scripts executable in Unity, generating interpretable video visualizations.

---

## Installation Instructions

### 1. Clone Our Repository
```bash
git clone https://github.com/your-username/virtualhome-llm-project.git
cd virtualhome-llm-project
```

### 2. Set Up a Virtual Environment

### 3. Install Dependencies

### 4. Clone and Install VirtualHome
```bash
git clone https://github.com/xavierpuigf/virtualhome.git
pip install virtualhome
pip install -r virtualhome/requirements.txt
```

5. Download and Configure the Unity Simulator

* Download the VirtualHome Unity Simulator from the official site.
* Unzip it to your chosen directory.
* Update ENV_VARS.py to specify:
 * SIMULATOR_PATH: path to the simulator executable
 * DATASET_BASE_PATH: dataset folder path
 * PROJECT_PATH: project directory path

6. Install Planning Solvers
```bash
pip install unified-planning
pip install pyperplan
pip install --upgrade networkx
pip install "unified-planning[pyperplan]"
```
Download Fast Downward from:
https://www.fast-downward.org

7. Set Up LLM Access: Get an API key for Gemini 2.5 or another supported LLM and add it in the ENV_VARS.py file.
8. update all the needed paths for ENV_VARS.py
SIMULATOR_PATH = ""
DATASET_BASE_PATH = ""
PROJECT_PATH = ""
GEMINI_API_KEY = ""

---

## Usage Instructions
### Run the Evaluation Pipeline
```bash
python core/helper_eval_solutions.py
```

## Technologies Used
Python – core programming language
VirtualHome – simulation environment for household tasks
PDDL – structured planning language
Pyperplan / Unified-Planning – symbolic planners
Fast Downward – external planner
LLMs (Gemini 2.5) – for goal translation and object filtering

## Project Structure (key files)

virtualhome-llm-project/
├── core/
│   ├── evaluate_pipeline.py             # runs the pipeline including PDDL problem generation, and planning; saves the output.
│   └── pddl_system/
│       ├── pddl_generator.py            # Generates PDDL domain and problem files from VirtualHome scene graphs.
│       ├── scene_loader.py              # Handles the loading of VirtualHome scenes and tasks. It validates task files, loads scene graphs, and initializes the Unity simulator for task execution. It also manages simulator health checks, port allocation, and cleanup.
│       ├── virtualhome_pddl_domain.pddl # Defines the PDDL domain for VirtualHome, including actions, predicates, and objects. It specifies the logical structure of tasks, such as movement, object manipulation, and interactions, enabling symbolic planners to generate valid plans for household tasks.
│       └── script_converter.py          # Converts PDDL plans into VirtualHome action scripts for simulation.
├── ENV_VARS.py                          # Configuration file for environment variables (e.g., paths, API keys).
├── requirements.txt                     # Python dependencies for the project.
└── README.md                            # Project documentation and usage instructions.

(the project also contains other files that are not as important and may be just residues from development)
