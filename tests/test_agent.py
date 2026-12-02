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
        assert "7 frames" in summary
        assert "critical" in summary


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
        assert "22 frames" in summary

        answer = by_name["answer_question"].invoke(
            {"question": "what objects were in the video?"}
        )
        assert "blue Ford F150" in answer

        events = by_name["query_by_object"].invoke({"object_text": "truck"})
        assert "Ford F150" in events
