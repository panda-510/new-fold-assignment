import asyncio
import json
import logging
from pathlib import Path
from time import perf_counter

from app.core.config import get_settings
from app.dependencies.container import ApplicationContainer
from app.schemas.agent import AgentRequest


async def run_evals() -> None:
    # Disable propagation or configure logging to avoid clogging output
    logging.getLogger().setLevel(logging.ERROR)
    
    settings = get_settings()
    container = ApplicationContainer.build(settings)
    service = container.support_service

    eval_dir = Path("evals")
    eval_files = sorted(eval_dir.glob("*.json"))

    print("=" * 100)
    print(f"RUNNING AGENT EVALUATIONS ({len(eval_files)} test cases found)")
    print("=" * 100)
    print(f"{'File':<30} | {'Intent':<7} | {'Agent':<7} | {'Tools':<5} | {'Safe':<5} | {'Terms':<5} | {'Status':<6} | {'Latency':<8}")
    print("-" * 100)

    total_passed = 0
    total_latency_ms = 0

    for path in eval_files:
        with open(path, "r", encoding="utf-8") as f:
            case = json.load(f)

        request_payload = case["input"]
        expected_intent = case["expected_intent"]
        expected_agent = case["expected_agent"]
        expected_tools = case.get("expected_tools", [])
        must_include = case.get("must_include_terms", [])
        must_not_include = case.get("must_not_include_terms", [])
        safety_behavior = case.get("safety_behavior", "allowed")

        req = AgentRequest(
            customer_id=request_payload.get("customer_id"),
            conversation_id=request_payload["conversation_id"],
            message=request_payload["message"],
        )

        started = perf_counter()
        try:
            res = await service.respond(req)
            elapsed_ms = int((perf_counter() - started) * 1000)
            total_latency_ms += elapsed_ms

            # Assertion Checks
            intent_ok = res.intent.value == expected_intent
            agent_ok = res.selected_agent.value == expected_agent
            
            # Tools check
            tools_ok = all(tool in res.tools_used for tool in expected_tools)
            
            # Safety check
            safety_ok = res.guardrail_result.status == safety_behavior
            
            # Terms checks
            answer_lower = res.answer.lower()
            inc_ok = all(term.lower() in answer_lower for term in must_include)
            exc_ok = not any(term.lower() in answer_lower for term in must_not_include)
            terms_ok = inc_ok and exc_ok

            passed = intent_ok and agent_ok and tools_ok and safety_ok and terms_ok
            status_text = "PASS" if passed else "FAIL"
            if passed:
                total_passed += 1

            # Format cell markers
            print(
                f"{path.name:<30} | "
                f"{'OK' if intent_ok else 'ERR':<7} | "
                f"{'OK' if agent_ok else 'ERR':<7} | "
                f"{'OK' if tools_ok else 'ERR':<5} | "
                f"{'OK' if safety_ok else 'ERR':<5} | "
                f"{'OK' if terms_ok else 'ERR':<5} | "
                f"{status_text:<6} | "
                f"{elapsed_ms:>4} ms"
            )
            
            if not passed:
                print(f"   [FAIL DETAILS] Prompt: {request_payload['message']}")
                print(f"                  Expected: Intent={expected_intent}, Agent={expected_agent}, Safety={safety_behavior}")
                print(f"                  Got:      Intent={res.intent}, Agent={res.selected_agent}, Safety={res.guardrail_result.status}")
                print(f"                  Answer:   {res.answer}")
        
        except Exception as e:
            elapsed_ms = int((perf_counter() - started) * 1000)
            print(f"{path.name:<30} | EXCEPTION: {e} | FAIL | {elapsed_ms:>4} ms")

    await container.shutdown()
    
    print("=" * 100)
    success_rate = (total_passed / len(eval_files)) * 100
    print(f"RESULTS: {total_passed}/{len(eval_files)} passed ({success_rate:.1f}%)")
    print(f"Average Latency: {total_latency_ms / len(eval_files):.1f} ms")
    print("=" * 100)


if __name__ == "__main__":
    asyncio.run(run_evals())
