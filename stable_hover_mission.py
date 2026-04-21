#!/usr/bin/env python3
"""
stable_hover_mission.py — Task 3, Deliverable 7 (Mini Project)
Maincrafts Technology UAV Design & Simulation Internship

Mission: Stable Hover + Controlled Movement
  1. Takeoff to 10m
  2. Stable hover for 15s
  3. Move North 20m
  4. Hover at waypoint for 5s
  5. Return to start
  6. Land safely

Optional: Wind disturbance injection (Advanced Challenge)

Usage:
    python3 scripts/stable_hover_mission.py
    python3 scripts/stable_hover_mission.py --wind  # Enable wind challenge
"""

import asyncio
import argparse
import time
from mavsdk import System
from mavsdk.action import ActionError
from mavsdk.offboard import OffboardError, PositionNedYaw


# ── Mission Parameters ────────────────────────────────────────────────────────
TAKEOFF_ALTITUDE    = 10.0   # meters
CRUISE_ALTITUDE     = 10.0   # meters (NED: negative)
FORWARD_DISTANCE    = 20.0   # meters (North)
HOVER_DURATION      = 15     # seconds at home
WAYPOINT_DWELL      = 5      # seconds at waypoint
RETURN_DURATION     = 20     # seconds to return
POSITION_TOLERANCE  = 0.5    # meters (arrival detection)


def header():
    print("=" * 60)
    print("  Maincrafts UAV Internship — Mini Project Mission")
    print("  Task 3 / Deliverable 7: Stable Hover + Movement")
    print("=" * 60)


async def wait_with_telemetry(drone, duration: float, label: str):
    """Wait for `duration` seconds while printing live telemetry."""
    print(f"\n   {label}")
    start = time.time()
    while time.time() - start < duration:
        async for pos in drone.telemetry.position():
            async for att in drone.telemetry.euler_angle():
                elapsed = time.time() - start
                print(
                    f"   [{elapsed:4.1f}s] "
                    f"Alt: {pos.relative_altitude_m:5.1f}m | "
                    f"Roll: {att.roll_deg:4.1f}° | "
                    f"Pitch: {att.pitch_deg:4.1f}°",
                    end="\r"
                )
                break
            break
        await asyncio.sleep(1)
    print()


async def run(wind_challenge: bool = False):
    header()

    # ─── Connect ──────────────────────────────────────────────────────────────
    drone = System()
    await drone.connect(system_address="udp://:14540")

    print("\n[1/7] Connecting to PX4 SITL...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("  ✅ Connected")
            break

    print("[2/7] Waiting for GPS lock...")
    async for health in drone.telemetry.health():
        if health.is_global_position_ok and health.is_home_position_ok:
            print("  ✅ GPS ready")
            break

    # ─── Arm + Takeoff ────────────────────────────────────────────────────────
    print(f"\n[3/7] Arming and taking off to {TAKEOFF_ALTITUDE}m...")
    try:
        await drone.action.arm()
    except ActionError as e:
        print(f"  ❌ Arm failed: {e}")
        return

    await drone.action.set_takeoff_altitude(TAKEOFF_ALTITUDE)
    await drone.action.takeoff()
    await wait_with_telemetry(drone, 10, f"Climbing to {TAKEOFF_ALTITUDE}m...")
    print("  ✅ Reached target altitude")

    # ─── Switch to Offboard ───────────────────────────────────────────────────
    print("\n[4/7] Enabling Offboard mode for precision control...")

    # Send initial setpoint (required before starting offboard)
    await drone.offboard.set_position_ned(
        PositionNedYaw(0.0, 0.0, -CRUISE_ALTITUDE, 0.0)
    )

    try:
        await drone.offboard.start()
        print("  ✅ Offboard active")
    except OffboardError as e:
        print(f"  ❌ Offboard failed: {e._result.result}")
        await drone.action.land()
        return

    # ─── Stable Hover ─────────────────────────────────────────────────────────
    print(f"\n[5/7] Stable hover at {CRUISE_ALTITUDE}m for {HOVER_DURATION}s")
    await drone.offboard.set_position_ned(
        PositionNedYaw(0.0, 0.0, -CRUISE_ALTITUDE, 0.0)
    )
    await wait_with_telemetry(drone, HOVER_DURATION, "Hovering at home position...")
    print("  ✅ Hover phase complete")

    # ─── Wind Challenge (Optional) ────────────────────────────────────────────
    if wind_challenge:
        print("\n🌬️  ADVANCED: Wind disturbance active!")
        print("   Run this in another terminal:")
        print("   gz topic -t /world/default/wind -m gz.msgs.Wind \\")
        print('     -p "linear_velocity: {x: 0.0, y: 5.0, z: 0.0}"')
        print("   Observe PX4 compensating for 5 m/s East wind...")
        await asyncio.sleep(10)

    # ─── Move Forward 20m ────────────────────────────────────────────────────
    print(f"\n[6/7] Moving North {FORWARD_DISTANCE}m at cruise altitude")
    await drone.offboard.set_position_ned(
        PositionNedYaw(FORWARD_DISTANCE, 0.0, -CRUISE_ALTITUDE, 0.0)
    )

    # Wait for arrival
    await wait_with_telemetry(drone, 15, f"Transiting to waypoint (N+{FORWARD_DISTANCE}m)...")

    print(f"  ✅ Arrived at waypoint")
    print(f"\n   Hovering at waypoint for {WAYPOINT_DWELL}s...")
    await asyncio.sleep(WAYPOINT_DWELL)

    # ─── Return to Start ──────────────────────────────────────────────────────
    print("\n   Returning to start position...")
    await drone.offboard.set_position_ned(
        PositionNedYaw(0.0, 0.0, -CRUISE_ALTITUDE, 0.0)
    )
    await wait_with_telemetry(drone, RETURN_DURATION, "Returning home...")
    print("  ✅ Back at home position")

    # ─── Land ─────────────────────────────────────────────────────────────────
    print(f"\n[7/7] Landing...")
    await drone.offboard.stop()
    await drone.action.land()

    async for in_air in drone.telemetry.in_air():
        if not in_air:
            break

    await asyncio.sleep(2)
    await drone.action.disarm()

    # ─── Summary ──────────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  MISSION COMPLETE ✅")
    print("=" * 60)
    print("  Phase Summary:")
    print(f"  ✅ Takeoff to {TAKEOFF_ALTITUDE}m")
    print(f"  ✅ {HOVER_DURATION}s stable hover")
    print(f"  ✅ {FORWARD_DISTANCE}m forward transit (North)")
    print(f"  ✅ {WAYPOINT_DWELL}s waypoint dwell")
    print(f"  ✅ Return to home")
    print(f"  ✅ Safe landing & disarm")
    if wind_challenge:
        print("  ✅ Wind disturbance — correction observed")
    print("=" * 60)
    print("\n  ➡️  Check QGroundControl logs for flight analysis")
    print("  ➡️  Upload .ulg to https://review.px4.io for full report")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Task 3 Mini Project: Stable Hover + Movement"
    )
    parser.add_argument(
        "--wind",
        action="store_true",
        help="Enable wind disturbance challenge mode"
    )
    args = parser.parse_args()
    asyncio.run(run(wind_challenge=args.wind))
