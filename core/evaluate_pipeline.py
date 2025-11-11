import re
import os
import time
import json

import ENV_VARS
from core.pddl_system import ScriptConverter
from core.pddl_virtualhome_system_modular import PDDLVirtualHomeSystem
from test_planner import run_unified_planner_string
from google import genai


class PipelineEvaluator:
    def __init__(self, system):
        """
        Initialize the evaluator with the PDDLVirtualHomeSystem instance.
        """
        self.system = system

    def evaluate_pipeline(self, task_id):
        """
        Run and evaluate the pipeline for a given task ID.
        """
        print(f"Evaluating pipeline for task ID: {task_id}")
        results = {
            "task_id": task_id,
            "object_reduction": None,
            "problem_legality": None,
            "planner_errors": None,
            "plan_correctness": None,
        }

        try:
            scene_graph_to_pddl_problem_output_dict = {}
            # Step 1: Load scene and task
            task = self.system.scene_loader.load_scene_and_task(task_id)
            scene_graph_to_pddl_problem_output_dict["loaded_task"] = task

            # Step 2: Convert to PDDL problem
            current_time = int(time.time())
            results["current_time"] = current_time
            pddl_problem = self.system.pddl_generator.scene_graph_to_pddl_problem(task, current_time=current_time,
                                                                                  output_dict=scene_graph_to_pddl_problem_output_dict)

            results["scene_graph_to_pddl_problem_output_dict"] = scene_graph_to_pddl_problem_output_dict

            # Step 4: Check legality of the problem file
            legality_issues = self.check_problem_legality(pddl_problem, task["initial_graph"])
            results["problem_legality"] = legality_issues

            # Step 5: Solve with planner and check for errors
            pddl_solution = None
            import threading

            def run_planner_with_timeout(domain, problem, timeout=300):
                """
                Run the planner with a timeout.
                """
                result = {"solution": None, "error": None}

                def planner_thread():
                    try:
                        result["solution"] = run_unified_planner_string(domain, problem)
                    except Exception as e:
                        result["error"] = str(e)

                thread = threading.Thread(target=planner_thread)
                thread.start()
                thread.join(timeout)

                if thread.is_alive():
                    result["error"] = f"Planner timed out after {timeout} seconds."
                    thread.join()  # Ensure the thread is cleaned up

                return result

            # Updated code
            try:
                planner_result = run_planner_with_timeout(
                    self.system.pddl_generator.virtualhome_domain_pddl, pddl_problem, timeout=300
                )
                if planner_result["error"]:
                    results["planner_errors"] = planner_result["error"]
                else:
                    results["planner_errors"] = None
                    results["pddl_solution"] = planner_result["solution"]
            except Exception as e:
                results["planner_errors"] = str(e)

            # Step 6: Evaluate the correctness of the plan
            if pddl_solution:
                plan_correctness = self.evaluate_plan_correctness(pddl_solution, task)
                results["plan_correctness"] = plan_correctness

            # Step 7: Convert PDDL plan to Virtual Home code
            if pddl_solution:
                script_converter = ScriptConverter(None)
                results["pddl_solution"] = pddl_solution
                vh_script = script_converter.pddl_to_virtualhome_script(pddl_solution)
                results["vh_script"] = vh_script

        except Exception as e:
            print(f"Error during evaluation: {e}")
            results["error"] = str(e)


        return results

    def check_problem_legality(self, pddl_problem, initial_graph):
        """
        Check if the generated PDDL problem file is legal.
        Compare entities in the problem file with the VirtualHome environment graph.
        """
        issues = []
        # Extract objects and goals from the PDDL problem
        objects = re.findall(r"\(:objects(.*?)\)", pddl_problem, re.DOTALL)
        goals = re.findall(r"\(:goal(.*?)\)", pddl_problem, re.DOTALL)

        # Check if all objects exist in the graph
        for obj in objects:
            if obj.strip() not in initial_graph:
                issues.append(f"Object not found in graph: {obj.strip()}")

        # Check if the goal is valid
        if not goals:
            issues.append("No goal specified in the problem file.")
        else:
            for goal in goals:
                if not self.is_goal_valid(goal, initial_graph):
                    issues.append(f"Invalid goal: {goal.strip()}")

        return issues if issues else "Legal"

    def is_goal_valid(self, goal, initial_graph):
        """
        Validate the goal against the VirtualHome environment graph.
        """
        # Example validation logic (can be expanded)
        return all(entity in initial_graph for entity in re.findall(r"\w+", goal))

    def evaluate_plan_correctness(self, pddl_solution, task):
        """
        Evaluate the correctness of the outputted plan using an LLM.
        """
        try:
            # Initialize the LLM client
            client = genai.Client(api_key=ENV_VARS.GEMINI_API_KEY)

            # Define the prompt for the LLM
            prompt = f"""
            You are an expert in PDDL planning and task evaluation. Analyze the following PDDL solution and task details.
            Determine if the plan achieves the task goals correctly and completely. If there are issues, explain them.

            Task Details:
            {json.dumps(task, indent=4)}

            PDDL Solution:
            {pddl_solution}

            Provide your evaluation in the following format:
            - Correctness: (Yes/No)
            - Issues: (List any issues or state "None" if there are no issues)
            - Suggestions: (Provide suggestions for improvement if applicable)
            """

            # Send the prompt to the LLM
            response = client.models.generate_content(
                model=ENV_VARS.GEMINI_MODEL_NAME,
                contents=prompt,
            )
            response = response.text.strip()
            return response

        except Exception as e:
            return f"Error during LLM evaluation: {e}"





    def evaluate_task_multiple_times(self, task_id, num_runs=5):
        """
        Evaluate the same task multiple times and return aggregated results.
        """
        aggregated_results = []
        for i in range(num_runs):
            print(f"Run {i + 1}/{num_runs}")
            result = self.evaluate_pipeline(task_id)
            print(f"Result: {result}")
            aggregated_results.append(result)
            # save results to json file
            current_time = int(time.time())
            result_file_name = f"single_result_{current_time}_{task_id}_{i}.json"
            print(f"saving single results to {result_file_name}")
            with open(result_file_name, 'w') as f:
                json.dump(result, f, indent=4)  # indent=4 for pretty printing

        return aggregated_results


# Example usage
def main(task_id):
    # Initialize the system
    system = PDDLVirtualHomeSystem(ENV_VARS.SIMULATOR_PATH, ENV_VARS.GEMINI_API_KEY)

    # Initialize the evaluator
    evaluator = PipelineEvaluator(system)

    # Evaluate a single task
    # single_result = evaluator.evaluate_pipeline(task_id)
    # print("Single Task Evaluation Result:")
    # print(single_result)

    # Evaluate the same task multiple times
    num_runs = 3
    multiple_results = evaluator.evaluate_task_multiple_times(task_id, num_runs)
    print(f"\nAggregated Results for Task {task_id} ({num_runs} runs):")
    for result in multiple_results:
        print(result)

    # save multiple_results to json file
    current_time = int(time.time())
    multiple_results_file_name = f"multiple_results_{current_time}_task_id_{task_id}_num_runs_{num_runs}.json"
    print("saving multiple results to", multiple_results_file_name)
    with open(multiple_results_file_name, 'w') as f:
        json.dump(multiple_results, f, indent=4)  # indent=4 for pretty printing

if __name__ == "__main__":
    for task_id in [0, 1, 2, 4, 7, 21, 25, 27, 36, 47]:
        main(task_id)

    # just load and print the task
    # for task_id in range(21, 100):
    #     print(f"Task {task_id}:")
    #     system = PDDLVirtualHomeSystem(ENV_VARS.SIMULATOR_PATH, ENV_VARS.GEMINI_API_KEY)
    #     task = system.scene_loader.load_scene_and_task(task_id)
    #     task["initial_graph"] = None  # remove initial graph for printing
    #     task["final_graph"] = None
    #     print("Loaded Task:")
    #     print(json.dumps(task, indent=4))