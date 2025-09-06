import os
import argparse
import time
from pathlib import Path

import mlflow

from src.config import (
    MLFLOW_TRACKING_URI,
    MLFLOW_EXPERIMENT_NAME,
    LLM_MODEL_NAME,
    AGENT_RESPONSE_TIMEOUT_SECONDS,
)
from src.main_orchestrator import Orchestrator, DEFAULT_GUEST_PERSONAS
from src.event_bus import EventType

mlflow.crewai.autolog()

def main(topic: str):
    """
    主函数，负责设置MLflow、运行Orchestrator并记录结果。
    """
    # 1. 设置 MLflow 环境
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    mlflow.set_experiment(MLFLOW_EXPERIMENT_NAME)

    # 2. 启动一个新的 MLflow Run
    with mlflow.start_run() as run:
        run_id = run.info.run_id
        print(f"🚀 Starting MLflow Run ID: {run_id}")
        print(f"   Topic: {topic}")
        print(f"   Experiment: {MLFLOW_EXPERIMENT_NAME}")

        # 3. 记录实验参数
        mlflow.log_param("topic", topic)
        mlflow.log_param("llm_model", LLM_MODEL_NAME)
        mlflow.log_param("agent_timeout_seconds", AGENT_RESPONSE_TIMEOUT_SECONDS)

        guest_names = [p["name"] for p in DEFAULT_GUEST_PERSONAS]
        mlflow.log_param("guests", ", ".join(guest_names))

        # 4. 运行编排器
        start_time = time.time()

        orchestrator = Orchestrator(topic=topic, guest_personas=DEFAULT_GUEST_PERSONAS)
        final_transcript, event_log = orchestrator.run()

        end_time = time.time()
        duration = end_time - start_time

        # 5. 保存产出物 (Artifacts)
        output_dir = Path("outputs")
        output_dir.mkdir(exist_ok=True)

        transcript_path = output_dir / "transcript.md"
        event_log_path = output_dir / "event_log.txt"

        transcript_path.write_text(final_transcript, encoding="utf-8")
        event_log_path.write_text(event_log, encoding="utf-8")

        mlflow.log_artifacts(str(output_dir), artifact_path="results")
        print(f"   📄 Artifacts saved to '{output_dir}' and logged to MLflow.")

        # 6. 记录实验指标 (Metrics)
        # 简单地从事件日志中计算一些指标
        num_turns = event_log.count(EventType.DIALOGUE.value)
        num_timeouts = event_log.count(EventType.TIMEOUT_ERROR.value)

        mlflow.log_metric("duration_seconds", duration)
        mlflow.log_metric("conversation_turns", num_turns)
        mlflow.log_metric("timeout_errors", num_timeouts)
        print(
            f"   📊 Metrics logged: duration={duration:.2f}s, turns={num_turns}, timeouts={num_timeouts}"
        )

        print(f"✅ Run {run_id} finished successfully.")


if __name__ == "__main__":
    # 使用 argparse 从命令行接收 topic 参数
    parser = argparse.ArgumentParser(
        description="Run the AI Podcast Generation Orchestra."
    )
    parser.add_argument(
        "--topic", type=str, required=True, help="The topic for the podcast episode."
    )
    args = parser.parse_args()

    main(args.topic)
    print(
        "\n💡 To view the results, run 'mlflow ui' in your terminal and open the provided URL."
    )
