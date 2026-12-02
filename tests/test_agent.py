from langchain_core.tools import BaseTool

from drone_agent.agent import SecurityAgent
from drone_agent.simulator import generate_scenario


def test_agent_process_and_summarize_emergency():
    with SecurityAgent(":memory:") as agent:
        for frame in generate_scenario("emergency"):
            agent.process_frame(frame)

        summary = agent.summarize_patrol()
        assert summary.endswith(".")
        assert summary.count(".") == 1
        assert "Ford F150" in summary
        assert "loitered" in summary
        assert "critical" in summary

        recs = agent.recommend_actions()
        assert any("docking station" in r.lower() for r in recs)
        assert any("perimeter" in r.lower() for r in recs)


def test_agent_answer_questions():
    with SecurityAgent(":memory:") as agent:
        for frame in generate_scenario("daily"):
            agent.process_frame(frame)

        truck_ans = agent.answer_question("show all truck events")
        assert "Ford F150" in truck_ans
        assert "Frame 6" in truck_ans
        assert "Frame 12" in truck_ans

        objs_ans = agent.answer_question("what objects were in the video?")
        assert "blue Ford F150" in objs_ans
        assert "white delivery van" in objs_ans

        count_ans = agent.answer_question("how many times did the F150 enter?")
        assert "2 time(s)" in count_ans
        assert "1 entering" in count_ans


def test_agent_langchain_tools():
    with SecurityAgent(":memory:") as agent:
        for frame in generate_scenario("daily"):
            agent.process_frame(frame)

        tools = agent.as_langchain_tools()
        assert len(tools) == 3
        assert all(isinstance(t, BaseTool) for t in tools)

        by_name = {t.name: t for t in tools}
        summary = by_name["summarize_patrol"].invoke({})
        assert "Ford F150" in summary
        assert "loitered" in summary
        assert summary.index("delivery van") < summary.index("Ford F150") < summary.index("loitered")

        answer = by_name["answer_question"].invoke(
            {"question": "what objects were in the video?"}
        )
        assert "blue Ford F150" in answer

        events = by_name["query_by_object"].invoke({"object_text": "truck"})
        assert "Ford F150" in events


def test_empty_db_and_unseen_object_queries():
    with SecurityAgent(":memory:") as empty_agent:
        assert "No patrol frames" in empty_agent.summarize_patrol()
        assert "No objects" in empty_agent.answer_question("what objects were in the video?")
        assert "No matching events" in empty_agent.answer_question("show all truck events")
        assert "No sightings" in empty_agent.answer_question("how many times did the F150 enter?")

    with SecurityAgent(":memory:") as agent:
        for frame in generate_scenario("daily"):
            agent.process_frame(frame)

        assert "No matching events" in agent.answer_question("show all helicopter events")
        assert "No sightings" in agent.answer_question("how many times did the motorcycle enter?")
        assert "Ford F150" in agent.answer_question("was there a truck in the video?")
        assert "main gate" in agent.answer_question("who was near the gate at night?")
        assert "night_loitering" in agent.answer_question("anything suspicious?")
        polite = agent.answer_question("what is the weather on Mars?")
        assert "Try asking about" in polite
