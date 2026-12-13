# Rubric 01: software principles and UML

## Rubric

-

## What we did

- Wrote the project guidelines (`CLAUDE.md`).
- **Don't repeat yourself:** the Kafka producer setup was copied in three places. It is now one function,
  `create_producer`, used by both publisher scripts and the citizen case agent.
- UML diagrams of the system, the four flows and the two main class structures: `docs/uml/`.

The helper lives inside the agent package so it is deployed with the agents. The scripts add that folder to
`sys.path`, which is the price of not creating a separate installable package.

## Where (files)

- `ADK_Agent/pulseai_agent/kafka_producer.py`, the two publisher scripts, `case_summarizer_agent/tools.py`
- `docs/uml/`

## Before

3 copies of the producer setup (BASELINE #3). No diagrams.

## After

1 copy. Tests written before the change still pass. 6 diagrams with sources.

Not verified: sending a message to a real Kafka cluster, or redeploying the agents. The class diagram includes the
allocation types added in rubric 10.

## Evidence (PRs/commits)

- Branches `rubric/01-kafka-producer` and `rubric/01-uml`
