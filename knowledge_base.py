"""Knowledge base of satellite / network operations (NOC) alarm types.

Each entry describes one alarm class an experienced satellite NOC engineer
would recognise: how severe it is, what usually causes it, and the first
action to take. The triage engine in ``triage.py`` matches incoming alarms
against the keywords / patterns defined here.

Severity scale (worst first): Critical, Major, Minor, Warning.
"""

SEVERITY_ORDER = {"Critical": 0, "Major": 1, "Minor": 2, "Warning": 3}

# Each alarm type:
#   id          - stable identifier
#   name        - human readable name
#   severity    - default severity when this alarm fires
#   keywords    - lowercase phrases that strongly indicate this alarm
#   telemetry   - optional {metric: (direction, threshold)} hints, where
#                 direction is "below" or "above"; used to boost a match
#                 when the alarm carries numeric telemetry
#   causes      - most probable causes, most likely first
#   first_action- the recommended immediate action
#   escalation  - when / to whom to escalate
ALARM_TYPES = [
    {
        "id": "hpa_fault",
        "name": "HPA Fault (High Power Amplifier)",
        "severity": "Critical",
        "keywords": ["hpa fault", "hpa fail", "hpa alarm", "high power amplifier",
                     "twta fault", "sspa fault", "amplifier fault", "hpa"],
        "telemetry": {"tx_power_dbw": ("below", 20.0)},
        "causes": [
            "HPA hardware failure (helix / power supply / fan failure)",
            "HPA overheated and shut down on thermal protection",
            "Waveguide switch in wrong position or RF mute left active",
            "Loss of AC/DC input power to the HPA rack",
        ],
        "first_action": "Check HPA front-panel status and fault log; if a redundant HPA is available, switch traffic to the standby unit via the waveguide switch and confirm carrier restoration on the spectrum analyser.",
        "escalation": "Escalate immediately to the teleport RF engineering team and notify affected customers - a failed HPA takes the uplink carrier off air.",
    },
    {
        "id": "lnb_failure",
        "name": "LNB Failure (Low Noise Block)",
        "severity": "Critical",
        "keywords": ["lnb fail", "lnb fault", "lnb alarm", "low noise block",
                     "lnb current", "lnb"],
        "telemetry": {"lnb_current_ma": ("below", 80.0)},
        "causes": [
            "LNB hardware failure",
            "LNB DC supply failure from the modem / power inserter",
            "Water ingress or damaged coax on the receive feed",
            "Feed horn obstruction or ice build-up",
        ],
        "first_action": "Measure LNB current draw and DC voltage at the modem RF port; swap to the redundant LNB (or a spare) and re-check receive level and Es/No.",
        "escalation": "Escalate to RF engineering if a swap does not restore the receive chain; raise a customer impact notice while the downlink is lost.",
    },
    {
        "id": "beacon_lock_loss",
        "name": "Beacon Receiver Lock Loss",
        "severity": "Major",
        "keywords": ["beacon lock", "beacon receiver", "beacon loss", "beacon unlock",
                     "beacon"],
        "telemetry": {"beacon_level_db": ("below", -95.0)},
        "causes": [
            "Antenna has drifted off the satellite (tracking problem)",
            "Beacon receiver hardware fault or wrong beacon frequency configured",
            "Heavy rain fade on the beacon frequency",
            "Satellite beacon anomaly (rare - check with satellite operator)",
        ],
        "first_action": "Check the beacon level trend and antenna tracking status; run a re-peak / step-track cycle and verify the configured beacon frequency against the satellite operator's data.",
        "escalation": "Escalate to antenna/tracking engineering if re-peaking fails; contact the satellite operator's control centre if multiple earth stations report the same loss.",
    },
    {
        "id": "esno_degradation",
        "name": "Es/No Degradation",
        "severity": "Major",
        "keywords": ["es/no", "esno", "eb/no", "ebno", "c/n degradation", "signal quality degraded",
                     "low es", "margin degraded"],
        "telemetry": {"es_no_db": ("below", 5.0)},
        "causes": [
            "Rain fade on the uplink or downlink path",
            "Antenna mispointing (wind load, tracking drift)",
            "Adjacent carrier interference raising the noise floor",
            "Degraded LNB performance or water in the feed",
        ],
        "first_action": "Compare Es/No trend with weather radar for the site and check the spectrum for interference; if clear-sky, re-peak the antenna and log values before/after.",
        "escalation": "Escalate to RF engineering if Es/No does not recover after weather clears or re-peaking; open an interference case if the noise floor is elevated.",
    },
    {
        "id": "rain_fade",
        "name": "Rain Fade",
        "severity": "Major",
        "keywords": ["rain fade", "rain attenuation", "heavy rain", "weather fade",
                     "precipitation", "downpour", "rain"],
        "telemetry": {"es_no_db": ("below", 6.0), "rain_rate_mm_h": ("above", 10.0)},
        "causes": [
            "Heavy precipitation in the slant path attenuating Ku/Ka-band signals",
            "Wet feed / radome losses adding to path attenuation",
        ],
        "first_action": "Confirm correlation with local rain gauge / weather radar; if ACM is available verify it has stepped down to a more robust MODCOD, and notify customers of a weather-related degradation with expected duration.",
        "escalation": "No escalation needed while the fade tracks the weather; escalate to RF engineering if levels do not recover within 30 minutes of the rain stopping.",
    },
    {
        "id": "carrier_interference",
        "name": "Carrier Interference",
        "severity": "Major",
        "keywords": ["interference", "interfering carrier", "unauthorised carrier",
                     "cross-pol", "crosspol", "adjacent carrier", "rogue carrier",
                     "carrier on carrier"],
        "telemetry": {},
        "causes": [
            "Another earth station transmitting on the same frequency (misconfigured uplink)",
            "Cross-polarisation leakage from poor antenna alignment at a remote site",
            "Terrestrial interference (e.g. 5G / radar in shared bands)",
            "Adjacent satellite interference",
        ],
        "first_action": "Capture the spectrum plot, measure the interfering carrier's frequency, bandwidth and power, and check whether it follows a schedule; do NOT raise own power to 'shout over' it.",
        "escalation": "Escalate to the satellite operator's interference / carrier management desk with spectrum captures for geolocation and shutdown of the offending uplink.",
    },
    {
        "id": "modem_lock_loss",
        "name": "Modem Lock Loss / Demodulator Unlock",
        "severity": "Major",
        "keywords": ["modem lock", "demod unlock", "demodulator unlock", "modem unlock",
                     "loss of lock", "rx lock loss", "modem"],
        "telemetry": {"es_no_db": ("below", 3.0)},
        "causes": [
            "Receive level too low (rain fade, antenna mispointing)",
            "Interference raising the noise floor above the demod threshold",
            "Modem hardware fault or configuration change",
            "Frequency offset outside the demodulator search range",
        ],
        "first_action": "Check receive Es/No and spectrum at the modem input; verify modem configuration (frequency, symbol rate, MODCOD) against the link plan, then reboot the modem only if levels and config are confirmed good.",
        "escalation": "Escalate to RF engineering if the input signal is clean but the demod will not lock - suspect modem hardware and swap to the redundant unit.",
    },
    {
        "id": "antenna_tracking_error",
        "name": "Antenna Tracking Error",
        "severity": "Major",
        "keywords": ["tracking error", "antenna tracking", "step track", "mispointing",
                     "pointing error", "antenna drive", "acu alarm", "tracking"],
        "telemetry": {"pointing_error_deg": ("above", 0.1)},
        "causes": [
            "Antenna controller (ACU) fault or encoder failure",
            "Wind loading pushing the antenna off peak",
            "Incorrect satellite ephemeris / NORAD data in the controller",
            "Mechanical drive problem (motor, gearbox, limit switch)",
        ],
        "first_action": "Check ACU status and tracking residuals; command a re-peak and watch whether tracking residuals settle; if the antenna hunts, place it in manual and peak on beacon level.",
        "escalation": "Escalate to mechanical/antenna engineering if residuals remain high or a drive fault is indicated - do not leave the antenna in a hunting state.",
    },
    {
        "id": "ups_power_alarm",
        "name": "UPS / Power Alarm",
        "severity": "Critical",
        "keywords": ["ups alarm", "ups on battery", "power fail", "mains fail",
                     "power alarm", "generator", "battery low", "ups"],
        "telemetry": {"battery_minutes_remaining": ("below", 30.0)},
        "causes": [
            "Utility mains failure - site running on UPS / generator",
            "UPS battery degraded or a UPS module fault",
            "Generator failed to start or fuel low",
            "Breaker trip in the power distribution",
        ],
        "first_action": "Confirm whether the site is on UPS or generator, check estimated battery runtime and generator fuel/status; shed non-essential loads and prepare for a controlled shutdown of non-critical systems if runtime is short.",
        "escalation": "Escalate immediately to facilities / site engineering and site management - power events are site-critical and time-boxed by battery runtime.",
    },
    {
        "id": "temperature_alarm",
        "name": "Equipment Room Temperature Alarm",
        "severity": "Minor",
        "keywords": ["temperature alarm", "high temperature", "over temperature",
                     "overtemp", "hvac", "air conditioning", "room temp", "temperature"],
        "telemetry": {"room_temp_c": ("above", 30.0)},
        "causes": [
            "HVAC / air-conditioning failure",
            "Blocked filters or poor airflow in the equipment room",
            "Extreme outside temperature overwhelming cooling capacity",
            "Faulty temperature sensor giving a false reading",
        ],
        "first_action": "Verify the reading with a second sensor or handheld thermometer; check HVAC running status and switch to the standby cooling unit if fitted; open a facilities ticket.",
        "escalation": "Escalate to facilities if temperature keeps rising above 35 C - equipment will start thermal shutdowns; notify NOC management of the risk to services.",
    },
    {
        "id": "fibre_cut",
        "name": "Fibre Cut / Optical Loss",
        "severity": "Critical",
        "keywords": ["fibre cut", "fiber cut", "optical loss", "loss of light",
                     "no light", "fibre break", "fiber break", "optical alarm"],
        "telemetry": {"rx_optical_power_dbm": ("below", -28.0)},
        "causes": [
            "Physical fibre cut (construction work, rodent damage)",
            "Dirty or damaged optical connector / patch lead",
            "Failed optical transceiver (SFP) at one end",
            "Bent fibre exceeding minimum bend radius in the patch panel",
        ],
        "first_action": "Check received optical power at both ends and swap in a known-good patch lead / SFP to isolate; if both directions are dark, treat as a cut and trigger the diverse path / protection switch.",
        "escalation": "Escalate to the fibre provider with circuit IDs and request an OTDR trace to locate the break; notify affected customers of a fibre outage.",
    },
    {
        "id": "router_interface_down",
        "name": "Router Interface Down",
        "severity": "Major",
        "keywords": ["interface down", "link down", "port down", "interface admin down",
                     "ethernet down", "router interface", "line protocol down"],
        "telemetry": {},
        "causes": [
            "Physical layer failure - cable, SFP or fibre fault",
            "Far-end device down or rebooting",
            "Interface shut administratively during maintenance and not restored",
            "Speed/duplex or MTU mismatch after a change",
        ],
        "first_action": "Check interface status and error counters, verify physical layer (link light, optical power), and check the far-end device status before changing any configuration.",
        "escalation": "Escalate to network engineering if the physical layer is proven good at both ends - arrange a loopback test to isolate the faulty segment.",
    },
    {
        "id": "gps_reference_loss",
        "name": "GPS / Timing Reference Loss",
        "severity": "Major",
        "keywords": ["gps loss", "gps reference", "timing reference", "10mhz",
                     "reference oscillator", "gps unlock", "gnss", "gps"],
        "telemetry": {},
        "causes": [
            "GPS antenna fault or obstructed sky view",
            "GPS receiver hardware failure",
            "Reference distribution amplifier fault",
            "Holdover oscillator drift after a long GPS outage",
        ],
        "first_action": "Check the GPS receiver status (satellites tracked, holdover state) and confirm the 10 MHz / 1PPS outputs are present; switch to the redundant reference if fitted.",
        "escalation": "Escalate to RF engineering if the reference does not recover - frequency reference errors degrade every carrier locked to it.",
    },
    {
        "id": "buc_alarm",
        "name": "BUC Alarm (Block Up Converter)",
        "severity": "Major",
        "keywords": ["buc alarm", "buc fault", "block up converter", "buc mute",
                     "buc temperature", "buc"],
        "telemetry": {"buc_temp_c": ("above", 85.0)},
        "causes": [
            "BUC overheating (failed fan / blocked airflow at the feed)",
            "BUC muted by the modem or antenna controller interlock",
            "DC supply to the BUC out of range",
            "BUC internal PLL unlock",
        ],
        "first_action": "Read the BUC status via its monitor port (temperature, mute state, PLL lock); clear any external mute/interlock first, then check cooling and DC supply before replacing the unit.",
        "escalation": "Escalate to RF engineering if the BUC reports an internal fault after mute, power and cooling are verified.",
    },
    {
        "id": "acm_degradation",
        "name": "ACM Degradation (Adaptive Coding & Modulation)",
        "severity": "Minor",
        "keywords": ["acm", "modcod", "adaptive coding", "throughput drop",
                     "modcod dropped", "dvb-s2x"],
        "telemetry": {"es_no_db": ("below", 7.0)},
        "causes": [
            "Weather fade forcing ACM to a more robust, lower-throughput MODCOD (working as designed)",
            "Interference or mispointing reducing margin so ACM cannot step back up",
            "ACM profile misconfigured after a modem change",
        ],
        "first_action": "Confirm the MODCOD change correlates with an Es/No drop; if it does, treat the root cause (weather/interference/pointing) rather than the modem, and record the capacity impact for the customer report.",
        "escalation": "No escalation while ACM tracks signal conditions; escalate to RF engineering if MODCOD stays low in clear-sky conditions.",
    },
    {
        "id": "waveguide_switch_alarm",
        "name": "Waveguide Switch / Redundancy Switch Alarm",
        "severity": "Minor",
        "keywords": ["waveguide switch", "redundancy switch", "switch position",
                     "rf switch", "transfer switch"],
        "telemetry": {},
        "causes": [
            "Switch failed to transfer on an HPA fault (mechanical or control fault)",
            "Position feedback sensor disagreeing with commanded position",
            "Redundancy controller fault",
        ],
        "first_action": "Verify the actual RF path with the spectrum analyser (which unit is radiating), then attempt a manual transfer under supervision; do not trust the position indication alone.",
        "escalation": "Escalate to RF engineering - a faulty redundancy switch removes protection for the next HPA failure.",
    },
    {
        "id": "lnb_lo_unlock",
        "name": "LNB Local Oscillator Unlock / Frequency Drift",
        "severity": "Minor",
        "keywords": ["lo unlock", "local oscillator", "frequency drift", "lnb drift",
                     "carrier offset", "frequency offset"],
        "telemetry": {},
        "causes": [
            "Ageing LNB local oscillator drifting with temperature",
            "Wrong LO frequency configured in the modem/receiver",
            "Reference (external 10 MHz) not reaching the LNB",
        ],
        "first_action": "Measure the carrier offset on the spectrum analyser and compare with the configured LO; correct the receive frequency offset in the demod as a workaround and plan an LNB swap.",
        "escalation": "Escalate to RF engineering to schedule replacement if drift exceeds the demodulator's tracking range.",
    },
]
