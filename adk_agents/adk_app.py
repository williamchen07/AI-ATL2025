# adk_app.py — Local ADK Orchestration App

from adk_agents.agents import (
    threat_monitor_agent,
    safe_zone_agent,
    route_planner_agent
)
from adk_agents.agents_real_time import real_time_threat_agent
from collections import Counter

def main():
    print("\n🌐 AI-ATL Local Agent Network Online")
    print("-----------------------------------")
    print("Available agents:")
    print("1️⃣ Threat Monitor Agent - analyzes live/simulated threats")
    print("2️⃣ Safe Zone Agent - finds nearby shelters and safe areas")
    print("3️⃣ Route Planner Agent - computes optimized evacuation routes")
    print("4️⃣ Real-Time Threat Monitor - fetches + classifies + saves real events")
    print("Type 'exit' to quit.\n")

    while True:
        command = input("Enter a command (analyze/find/route/monitor): ").strip().lower()
        if command == "exit":
            print("👋 Shutting down AI-ATL Agent Network.")
            break

        # ---- Simple Threat Analysis ----
        elif command.startswith("analyze"):
            text = input("Enter threat description: ")
            print("\n🧠 Threat Monitor Agent:")
            try:
                result = threat_monitor_agent.run("_classify_threat", text)
                print("Result:", result)
            except Exception as e:
                print("Error:", e)

        # ---- Safe Zone ----
        elif command.startswith("find"):
            coords = input("Enter coordinates (lat, lon): ")
            try:
                lat_str, lon_str = coords.split(",")
                lat = float(lat_str.strip())
                lon = float(lon_str.strip())
                print("\n📍 Safe Zone Agent:")
                args = {"lat": lat, "lon": lon}
                result = safe_zone_agent.tools[0](args)
                print("Result:", result)
            except Exception as e:
                print("Error:", e)

        # ---- Route Planner ----
        elif command.startswith("route"):
            start = input("Enter start coordinates (lat, lon): ")
            end = input("Enter end coordinates (lat, lon): ")
            try:
                start_lat, start_lon = map(float, start.split(","))
                end_lat, end_lon = map(float, end.split(","))
                print("\n🛣️ Route Planner Agent:")
                args = {
                    "start_lat": start_lat,
                    "start_lon": start_lon,
                    "end_lat": end_lat,
                    "end_lon": end_lon
                }
                result = route_planner_agent.tools[0](args)
                print("Result:", result)
            except Exception as e:
                print("Error:", e)

        # ---- Real-Time Threat Monitoring (mobile-friendly summary) ----
        elif command.startswith("monitor"):
            city = input("Enter city (or leave blank for auto-detect): ").strip() or None
            print("\n🌐 Real-Time Threat Monitor Agent:")
            try:
                # Fetch events from all sources
                rss_events = real_time_threat_agent.run("fetch_rss", city)
                police_events = real_time_threat_agent.run("fetch_police")
                news_events = real_time_threat_agent.run("fetch_newsapi", city)

                all_events = rss_events + police_events + news_events
                print(f"\nTotal events fetched: {len(all_events)}")

                # Classify and save each event
                saved_summary = []
                for event in all_events:
                    text = event.get("text") or event.get("description") or event.get("title") or ""
                    result = real_time_threat_agent.run("classify_and_save", text)
                    saved_summary.append({
                        "source": event.get("source", "Unknown"),
                        "threat_type": result["threat_type"],
                        "text": text[:50] + ("..." if len(text) > 50 else "")
                    })

                # 🔹 Summarize by threat type
                threat_counts = Counter([e["threat_type"] for e in saved_summary])
                print("\n📊 Threat Type Summary:")
                for threat, count in threat_counts.items():
                    print(f" - {threat}: {count}")

                # 🔹 Summarize by source
                source_counts = Counter([e["source"] for e in saved_summary])
                print("\n📰 Event Sources:")
                for source, count in source_counts.items():
                    print(f" - {source}: {count}")

                # 🔹 Optional: show top 5 recent events
                print("\n📝 Sample Recent Events:")
                for event in saved_summary[:5]:
                    print(f" [{event['source']}] {event['threat_type']} - {event['text']}")

            except Exception as e:
                print("Error:", e)

        else:
            print("❌ Unknown command. Try 'analyze', 'find', 'route', or 'monitor'.")

        print("\n-----------------------------------\n")


if __name__ == "__main__":
    main()
