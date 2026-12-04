# AI-Assisted NOC Alarm Triage

A small, dependency-free Python tool that triages satellite / network
operations (NOC) alarms the way an experienced NOC engineer does: it reads
the alarm, classifies it by **severity**, lists the **probable causes**,
recommends the **first action**, and says **when to escalate**.

## The problem

A satellite teleport NOC can receive hundreds of alarms in a shift — RF,
antenna, power, environmental, IP network — all arriving as terse text from
different monitoring systems. The first minutes matter: a failed HPA takes a
carrier off air, while a temperature alarm may have hours of margin. Junior
operators (and tired operators at 3 a.m.) benefit from a tool that instantly
applies the triage knowledge senior engineers carry in their heads, so the
critical alarms get attention first and nobody starts troubleshooting in
the wrong place.

## Honest note on the "AI"

There is **no machine-learning model, no external API and no network call**
in this project. The "AI" is a **transparent scoring / knowledge engine**:
a curated knowledge base of real satellite NOC alarm types, matched against
incoming alarms with explainable keyword, pattern and telemetry rules.
Every classification can be traced back to the exact keywords and telemetry
thresholds that produced it — which is what you want in an operations tool.
Pure Python 3 standard library only.

## How the engine works

1. **Knowledge base** (`knowledge_base.py`) — 17 alarm types (HPA fault,
   LNB failure, beacon lock loss, Es/No degradation, rain fade, carrier
   interference, modem lock loss, antenna tracking error, UPS/power,
   temperature, fibre cut, router interface down, GPS reference loss, BUC
   alarm, ACM degradation, waveguide switch, LNB LO unlock). Each entry has
   a severity, keywords, optional telemetry thresholds, probable causes,
   a first action and escalation guidance.
2. **Matching** (`triage.py`) — the alarm text is scored against every
   alarm type: each keyword found earns points (longer, more specific
   phrases earn more), and numeric telemetry that agrees with an alarm
   type's thresholds (e.g. Es/No below 6 dB plus a high rain rate) adds a
   bonus. The highest score wins; the report shows a confidence value.
3. **Fallback** — if nothing matches, the alarm is returned as
   *Unclassified* (Warning) with safe generic guidance: acknowledge, record,
   check service impact, gather telemetry. The tool never guesses wildly.
4. **Report** (`main.py`) — results are sorted worst-severity first
   (Critical → Major → Minor → Warning) so the top of the report is what
   the operator should work on first.

## Run it

```bash
python3 main.py                       # triages examples/sample_alarms.json
python3 main.py --file my_alarms.json # triage your own alarm file
python3 -m unittest discover -s tests -v   # run the tests
```

Alarm file format (JSON list):

```json
[
  {
    "source": "ANT-1 / HPA-1",
    "text": "HPA fault: high power amplifier failed, uplink carrier lost",
    "telemetry": {"tx_power_dbw": 0.0}
  }
]
```

`source` and `telemetry` are optional.

## Sample output (abridged)

```
==============================================================================
  SATELLITE NOC - ALARM TRIAGE REPORT
==============================================================================
  Alarms triaged: 10   Critical: 3   Major: 6   Minor: 1   Warning: 0
==============================================================================

[1] [CRITICAL] HPA Fault (High Power Amplifier)
    Source     : ANT-1 / HPA-1
    Alarm      : HPA fault: high power amplifier failed, uplink carrier lost, no RF output
    Telemetry  : tx_power_dbw=0.0
    Confidence : 100%
    Probable causes:
      - HPA hardware failure (helix / power supply / fan failure)
      - HPA overheated and shut down on thermal protection
      - Waveguide switch in wrong position or RF mute left active
      - Loss of AC/DC input power to the HPA rack
    First action: Check HPA front-panel status and fault log; if a redundant HPA is
    available, switch traffic to the standby unit via the waveguide switch and
    confirm carrier restoration on the spectrum analyser.
    Escalation  : Escalate immediately to the teleport RF engineering team and
    notify affected customers - a failed HPA takes the uplink carrier off air.
```

Full classification of the 10 sample alarms: 3 Critical (HPA fault, UPS/power,
fibre cut), 6 Major (router interface down, carrier interference, BUC alarm,
rain fade, modem lock loss, beacon lock loss), 1 Minor (temperature).

## Project layout

```
ai-noc-alert-triage/
├── knowledge_base.py        # 17 alarm types: severity, causes, actions
├── triage.py                # scoring / matching engine + fallback
├── main.py                  # CLI: loads alarms, prints sorted report
├── examples/
│   └── sample_alarms.json   # 10 varied sample alarms
└── tests/
    └── test_triage.py       # unittest: rain fade, HPA fault, unknown
                             # fallback, knowledge-base size, severity sort
```

## Extending it

Add an alarm type by appending one entry to `ALARM_TYPES` in
`knowledge_base.py` — no engine changes needed. In a production NOC this
pattern can sit behind an NMS webhook or syslog listener; the engine itself
is a single pure function (`triage_alarm`) that is trivial to embed.

## About the author

Built by **Mohammad Monirul Islam** — Senior Satellite Network Engineer at
SES Satellites, Tokyo; previously Principal Technician, NOC at Intelsat
(Intelsat Best Employee Award, January 2024). The alarm types, causes and
first actions reflect real teleport / satellite NOC operating experience.
