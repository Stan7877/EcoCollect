# AI Usage Transparency Report

This document outlines the role of Artificial Intelligence (AI) tools in the development of the **EcoCollect** Waste Collection Optimization project.

## 🤖 Role of AI in Development

Throughout the project's lifecycle, AI coding assistants (including Google Antigravity/Gemini) were utilized to accelerate development and improve code quality. The primary areas of assistance included:

- **Architecture Design**: Suggesting the multi-level service model (Level 1-5) and separating data generation from routing logic.
- **Algorithm Implementation**: Providing boilerplate and refinement for heuristics such as Nearest Neighbour, 2-opt, and Clarke–Wright Savings.
- **Frontend Optimization**: Assisting with the implementation of a high-performance Leaflet animation layer using imperative updates to achieve 60fps.
- **Debugging & Troubleshooting**: Identifying Python import issues, fixing React re-render loops, and resolving asynchronous state conflicts.
- **Documentation**: Aiding in the creation of technical reports, walkthroughs, and README files.

## ⚠️ Note on Conversation History

Due to platform-specific session limits, environment resets, and the iterative nature of the development process across multiple sessions, some of the earlier design discussions and debugging logs could not be fully preserved or restored. 

As a result, only the most recent and critical conversation summaries and artifacts are included in the project history. This document serves as a summary of the contributions made during those non-recoverable phases.

## 🛠️ Human-in-the-Loop Process

While AI provided significant assistance, the final project is the result of a rigorous human-directed process:

- **Final Integration**: All AI-suggested components were manually integrated and adapted to the specific project requirements.
- **Testing & Validation**: Every algorithm and scenario (50, 100, 500 points) was manually tested and validated using custom verification scripts.
- **Business Logic Enforcement**: Critical constraints, such as the specific waste generation bounds (150-400kg and 300-600kg), were manually implemented and verified to ensure compliance with the professor's requirements.
- **Quality Assurance**: The final UI polish, color palette selection, and performance benchmarking were performed manually to ensure a premium user experience.

## 💬 Example AI Interaction Prompts

To illustrate how AI was used as a development assistant, the following are reconstructed examples of typical prompts sent to the AI during the project. These represent the types of technical guidance and boilerplate generation provided by the AI.

### Example 1 – Algorithm implementation
**Prompt sent to the AI:**
> "I need to implement a Waste Collection Routing solution in Python. Can you provide the code for a Nearest Neighbour heuristic that starts and ends at a Depot? Also, once the route is constructed, can you show me how to apply a 2-opt swap improvement to untangle any edge crossings and reduce the total distance?"
>
**Goal:** To obtain a robust baseline implementation of core VRP heuristics that could then be tailored to the project's specific data structures and constraints.

### Example 2 – Performance metrics
**Prompt sent to the AI:**
> "In my waste collection simulation, I have a list of truck routes. Each route contains the total distance in meters and the sum of waste collected in kilograms. Can you give me the formula and a Python snippet to compute the efficiency metric in tons per kilometer for each truck, and finally the fleet average?"
>
**Goal:** To ensure the mathematical correctness of the primary KPI (tons/km) and its reliable computation across different fleet sizes.

### Example 3 – Frontend map animation
**Prompt sent to the AI:**
> "My React Leaflet map is lagging when I try to animate 20 trucks moving simultaneously along 500 points. Can you suggest a way to update the marker positions imperatively to bypass React's standard re-render cycle? Also, how can I calculate the truck's bearing (rotation angle) from one coordinate to the next so it looks like it's following the road?"
>
**Goal:** To achieve high-performance, smooth (60fps) animations for large-scale scenarios which are critical for the final demonstration.

### Example 4 – Debugging
**Prompt sent to the AI:**
> "My Flask backend is throwing a `ModuleNotFoundError` when I try to import the routing service from `backend.routing`. I have an `__init__.py` file in the folder, but it still fails. Can you help me troubleshoot my PYTHONPATH and package structure?"
>
**Goal:** To quickly resolve environment-specific technical blockers that would otherwise delay development.



