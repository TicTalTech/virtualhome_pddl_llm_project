from core.pddl_system import ScriptConverter



def main():
    solutions_folder = r"C:\Users\talsc\PycharmProjects\virtualhome_llm_project\core"
    # a solution is a file that starts with "single_results"
    # the name is "single_result_{current_time}_{task_id}_{i}.json"
    import os
    import json
    solution_files = [f for f in os.listdir(solutions_folder) if f.startswith("single_result") and f.endswith(".json")]
    all_solutions = []
    for solution_file in solution_files:
        solution_path = os.path.join(solutions_folder, solution_file)
        with open(solution_path, 'r') as f:
            solution_data = json.load(f)
            current_time = solution_file.split("_")[2]
            task_id = solution_file.split("_")[3]
            all_solutions.append({"time_stamp": current_time, "task_id": task_id, "data": solution_data})

    print(f"Loaded {len(all_solutions)} solutions.")

    # print how many solutions from each task_id
    from collections import defaultdict
    task_id_counts = defaultdict(int)
    for solution in all_solutions:
        task_id_counts[solution["task_id"]] += 1
    print("Number of solutions per task_id:")
    for task_id, count in task_id_counts.items():
        print(f"Task ID {task_id}: {count} solutions")

    print("-" * 50)

    number_of_printed_solutions = 0
    number_of_solved_solutions = 0
    number_of_printed_solutions_by_task_id = defaultdict(int)
    number_of_solved_solutions_by_task_id = defaultdict(int)
    solved_solutions = []

    for solution in all_solutions:
        task_id = solution["task_id"]
        # if task_id == "1":
        #     continue

        time_stamp = solution["time_stamp"]
        print(f"Evaluating solutions for Task ID {task_id} at time T{time_stamp}")
        data = solution["data"]
        if "error" in data:
            if data["error"] in ["Server disconnected without sending a response.",
                                 "[Errno 11001] getaddrinfo failed"]:
                continue
        if "scene_graph_to_pddl_problem_output_dict" not in data:
            data["scene_graph_to_pddl_problem_output_dict"] = {}
        data["scene_graph_to_pddl_problem_output_dict"]["full_pddl_problem"] = None
        data["plan_correctness"] = None
        if "loaded_task" not in data["scene_graph_to_pddl_problem_output_dict"]:
            data["scene_graph_to_pddl_problem_output_dict"]["loaded_task"] = {}
        data["scene_graph_to_pddl_problem_output_dict"]["loaded_task"]["initial_graph"] = None
        data["scene_graph_to_pddl_problem_output_dict"]["loaded_task"]["final_graph"] = None
        data["problem_legality"] = None

        if "pddl_solution" in data and data["pddl_solution"] is not None:
            number_of_solved_solutions += 1
            number_of_solved_solutions_by_task_id[task_id] += 1
            solved_solutions.append(solution)


        print(json.dumps(data, indent=4))
        number_of_printed_solutions += 1
        number_of_printed_solutions_by_task_id[task_id] += 1
        print("-" * 50)

    print(f"Printed {number_of_printed_solutions} solutions.")
    print(f"Solved {number_of_solved_solutions} solutions.")

    for task_id in task_id_counts.keys():
        print(f"Task ID {task_id}: Printed {number_of_printed_solutions_by_task_id[task_id]} solutions, "
              f"Solved {number_of_solved_solutions_by_task_id[task_id]} solutions.")

    print("*" * 50)

    for solution in solved_solutions:
        if solution["task_id"] == "1":
            continue
        print(f"task_id: {solution["task_id"]}")
        pddl_goal = solution["data"]["scene_graph_to_pddl_problem_output_dict"]["goal_pddl"]
        if "vh_script" in solution["data"]:
            vh_script = solution["data"]["vh_script"]
        else:
            pddl_script = solution["data"]["pddl_solution"]
            converter = ScriptConverter(comm=None)  # comm not needed for this test
            vh_script = converter.pddl_to_virtualhome_script(pddl_script, should_print=False)

        print(f"len of vh_script: {len(vh_script)}")
        print(json.dumps(vh_script, indent=4))
        print(f"the goal used for the pddl problem file is: {pddl_goal}")
        print("-" * 50)


# a functions that iterates over the files
# if they have "scene_graph_to_pddl_problem_output_dict" "updated_number_of_nodes"
# print the number

def evaluate_updated_numbers():
    solutions_folder = r"C:\Users\talsc\PycharmProjects\virtualhome_llm_project\core"
    import os
    import json
    solution_files = [f for f in os.listdir(solutions_folder) if f.startswith("single_result") and f.endswith(".json")]
    reduced_node_number_for_tasks = {}
    reduced_edge_number_for_tasks = {}
    for solution_file in solution_files:
        solution_path = os.path.join(solutions_folder, solution_file)
        with open(solution_path, 'r') as f:
            solution_data = json.load(f)
            task_id = solution_file.split("_")[3]
            if task_id not in reduced_node_number_for_tasks:
                reduced_node_number_for_tasks[task_id] = []
                reduced_edge_number_for_tasks[task_id] = []
            if "scene_graph_to_pddl_problem_output_dict" in solution_data:
                sg_to_pddl_dict = solution_data["scene_graph_to_pddl_problem_output_dict"]
                if "updated_number_of_nodes" in sg_to_pddl_dict:
                    updated_number_of_nodes = sg_to_pddl_dict["updated_number_of_nodes"]
                    updated_number_of_edges = sg_to_pddl_dict["updated_number_of_edges"]
                    print(f"Task ID {task_id}: Updated Number of Nodes = {updated_number_of_nodes}, "
                          f"Updated Number of Edges = {updated_number_of_edges}")
                    reduced_node_number_for_tasks[task_id].append(updated_number_of_nodes)
                    reduced_edge_number_for_tasks[task_id].append(updated_number_of_edges)


    print("Summary of Reduced Numbers:")
    for task_id in reduced_node_number_for_tasks:
        node_numbers = reduced_node_number_for_tasks[task_id]
        edge_numbers = reduced_edge_number_for_tasks[task_id]
        if node_numbers:
            avg_nodes = sum(node_numbers) / len(node_numbers)
            avg_edges = sum(edge_numbers) / len(edge_numbers)
            print(f"Task ID {task_id}: Average Reduced Number of Nodes = {avg_nodes} (times {290 / avg_nodes}), "
                  f"Average Reduced Number of Edges = {avg_edges} (times {5702 / avg_edges})")


    # initial number of nodes is 290
    # initial number of edges is 5702

    # expl


# print all the unique tasks from
#        "scene_graph_to_pddl_problem_output_dict": {
#             "loaded_task": {
#                 "id": 2,
#                 "task_id": 2,
#                 "title": "Go to toilet",
#                 "description": "walk to bathroom , run to toilet",
#                 "initial_graph": null,
#                 "final_graph": null
#             },

def print_unique_tasks():
    solutions_folder = r"C:\Users\talsc\PycharmProjects\virtualhome_llm_project\core"
    import os
    import json
    solution_files = [f for f in os.listdir(solutions_folder) if f.startswith("single_result") and f.endswith(".json")]
    unique_tasks = {}
    for solution_file in solution_files:
        solution_path = os.path.join(solutions_folder, solution_file)
        with open(solution_path, 'r') as f:
            solution_data = json.load(f)
            if "scene_graph_to_pddl_problem_output_dict" in solution_data:
                sg_to_pddl_dict = solution_data["scene_graph_to_pddl_problem_output_dict"]
                if "loaded_task" in sg_to_pddl_dict:
                    loaded_task = sg_to_pddl_dict["loaded_task"]
                    task_id = loaded_task.get("task_id", None)
                    title = loaded_task.get("title", "")
                    description = loaded_task.get("description", "")
                    if task_id is not None and task_id not in unique_tasks:
                        unique_tasks[task_id] = {
                            "title": title,
                            "description": description
                        }

    print("Unique Tasks:")
    for task_id, task_info in unique_tasks.items():
        print(f"Task ID {task_id}: Title = {task_info['title']}, Description = {task_info['description']}")

if __name__ == '__main__':
    main()
    # evaluate_updated_numbers()
    # print_unique_tasks()
