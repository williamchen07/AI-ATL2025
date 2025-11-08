# backend/agents/coordination_agent.py
from .threat_agent import ThreatAgent
from .safe_zone_agent import SafeZoneAgent
from .evacuation_agent import EvacuationAgent
from .alert_agent import AlertAgent
from .crowd_agent import CrowdAgent

class CoordinationAgent:
    """Master agent that orchestrates all others for full scenario handling."""

    def __init__(self):
        self.threat = ThreatAgent()
        self.safezone = SafeZoneAgent()
        self.evac = EvacuationAgent()
        self.alert = AlertAgent()
        self.crowd = CrowdAgent()

    def handle_scenario(self, user_location: dict, data_sources: dict, crowd_reports: list[str]):
        # Step 1: Analyze threat
        threat_result = self.threat.analyze_threat(data_sources)

        # Step 2: Process crowdsourced reports
        crowd_summary = self.crowd.verify_reports(crowd_reports)

        # Step 3: Find safe zones
        safezones = self.safezone.find_safe_zones(user_location, threat_result["threat_analysis"])

        # Step 4: Plan route to safest zone
        evac_route = self.evac.plan_route(user_location, safezones, threat_result["threat_analysis"])

        # Step 5: Generate alert
        alert = self.alert.generate_alert("High", threat_result["threat_analysis"])

        return {
            "threat": threat_result,
            "crowd_summary": crowd_summary,
            "safezones": safezones,
            "route": evac_route,
            "alert": alert
        }
