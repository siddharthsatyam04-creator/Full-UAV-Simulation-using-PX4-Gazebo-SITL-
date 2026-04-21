# Deliverable 7 — Mini Project: Stable Hover + Controlled Movement
**UAV Design & Simulation Internship | Task 3 | Maincrafts Technology**

---

## Mission Overview

This mini project simulates an **industry-style inspection mission** where a drone must:
1. Take off to a fixed 10m altitude
2. Maintain a stable hover
3. Move forward 20m (simulating a transect flight)
4. Return to the starting point
5. Land safely

This mirrors real-world use cases in agricultural spraying, infrastructure inspection, and delivery drones.

---

## Mission Profile Diagram

```
Start                  Waypoint 1             Waypoint 2
  │                        │                      │
  │   Takeoff             Hover                 Forward
  ▼   to 10m              15s                    20m
[GND]══════════════════════════════════════════[WP2]
  ║                                               ║
  ║                   Return                      ║
  ╚═══════════════════════════════════════════════╝
  │
  ▼
[LAND]

Altitude: 10m throughout cruise phase
Speed: 3 m/s
```

---

## Full Mission Script

```python
# scripts/stable_hover_mission.py
"""
Task 3 Mini Project: Stable Hover + Controlled Movement
Maincrafts Technology UAV Internship

Mission:
  1. Takeoff to 10m
  2. Hover for 15 seconds
  3. Move forward (North) 20m
  4. Hover for 5 seconds
  5. Return to start position
  6. Land
"""

import asyncio
from mavsdk import System
from mavsdk.action import ActionError
from mavsdk.offboard import (
    OffboardError,
    PositionNedYaw,
    VelocityNedYaw
)

async def run():
    drone = System()
    await drone.connect(system_address="udp://:14540")

    # ─── CONNECT ─────────────────────────────────────────
    print("⏳ Connecting to drone...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("✅ Connected to PX4 SITL")
            break

    # Wait for global position estimate
    print("⏳ Waiting for position estimate...")
    async for health in drone.telemetry.health():
        if health.is_global_position_ok and health.is_home_position_ok:
            print("✅ Position estimate ready")
            break

    # ─── TAKEOFF ─────────────────────────────────────────
    print("\n🚀 PHASE 1: Arming and Takeoff")
    await drone.action.arm()
    print("  ✅ Armed")

    await drone.action.set_takeoff_altitude(10.0)
    await drone.action.takeoff()
    print("  ✈️  Taking off to 10m...")
    await asyncio.sleep(10)  # Wait for climb to complete

    # Print current telemetry
    async for position in drone.telemetry.position():
        print(f"  📍 Current altitude: {position.relative_altitude_m:.1f}m")
        break

    # ─── SWITCH TO OFFBOARD FOR PRECISION CONTROL ────────
    print("\n🎯 PHASE 2: Switching to Offboard mode")

    # Must send initial setpoint before enabling offboard
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -10.0, 0.0))

    try:
        await drone.offboard.start()
        print("  ✅ Offboard mode enabled")
    except OffboardError as error:
        print(f"  ❌ Offboard failed: {error._result.result}")
        await drone.action.land()
        return

    # ─── STABLE HOVER ────────────────────────────────────
    print("\n⏱️  PHASE 3: Stable Hover at 10m for 15 seconds")
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -10.0, 0.0))
    await asyncio.sleep(15)
    print("  ✅ Hover phase complete")

    # ─── MOVE FORWARD 20m ────────────────────────────────
    print("\n➡️  PHASE 4: Moving North 20m at 3 m/s")
    # NED frame: North = +X, altitude = negative Z
    await drone.offboard.set_position_ned(PositionNedYaw(20.0, 0.0, -10.0, 0.0))

    # Monitor progress
    start_north = None
    async for odom in drone.telemetry.odometry():
        if start_north is None:
            start_north = odom.position_body.x_m
        current_north = odom.position_body.x_m
        progress = current_north - start_north
        print(f"  📍 Progress: {progress:.1f}m / 20m", end="\r")
        if progress >= 19.5:
            break

    print(f"\n  ✅ Reached waypoint (20m North)")

    # Hover at waypoint
    print("\n⏱️  Hovering at waypoint for 5 seconds...")
    await asyncio.sleep(5)

    # ─── RETURN TO START ─────────────────────────────────
    print("\n↩️  PHASE 5: Returning to start position")
    await drone.offboard.set_position_ned(PositionNedYaw(0.0, 0.0, -10.0, 0.0))
    await asyncio.sleep(15)  # Allow time to return
    print("  ✅ Returned to home position")

    # ─── LAND ─────────────────────────────────────────────
    print("\n🛬 PHASE 6: Landing")
    await drone.offboard.stop()
    await drone.action.land()
    print("  🛬 Landing initiated...")

    async for in_air in drone.telemetry.in_air():
        if not in_air:
            print("  ✅ Landed successfully!")
            break

    await drone.action.disarm()
    print("\n✅ MISSION COMPLETE!")
    print("=" * 40)
    print("Mission Summary:")
    print("  ✅ Takeoff to 10m")
    print("  ✅ 15s stable hover")
    print("  ✅ 20m forward transit")
    print("  ✅ Return to home")
    print("  ✅ Safe landing")

asyncio.run(run())
```

---

## Advanced Challenge: Wind Disturbance Simulation

To observe how PX4's position controller compensates for wind disturbances:

```bash
# Terminal: Inject 5 m/s East wind into Gazebo
gz topic -t /world/default/wind \
  -m gz.msgs.Wind \
  -p "linear_velocity: {x: 0.0, y: 5.0, z: 0.0}"

# Observe in QGC:
# 1. Drone momentarily moves East (wind pushes it)
# 2. Position PID detects error from GPS setpoint
# 3. Drone leans West (counter-thrust) to return to position
# 4. Settles back at original GPS coordinates
```

### What to Observe

| Event | Telemetry Signature |
|-------|-------------------|
| Wind onset | Y position error spike |
| Controller response | Roll angle increases (leaning into wind) |
| Recovery | Y position returns to 0.0m |
| Steady state | Constant roll offset = wind compensation angle |

---

## System Behavior Explanation

### Why does the drone tilt to compensate for wind?

A quadcopter generates thrust only **perpendicular to its rotor plane**. To move horizontally (or resist horizontal wind), it must **tilt** in the desired direction. The required tilt angle θ for wind compensation is:

```
θ = arctan(F_wind / F_gravity)
  = arctan(mass × wind_acceleration / mass × 9.81)
  = arctan(wind_force / weight)
```

For a 1.5 kg drone in 5 m/s wind (drag force ~2N):
```
θ = arctan(2 / 1.5 × 9.81) ≈ 7.8°
```

This matches what you'll observe in the QGC attitude display during wind injection.

### PID Response to Wind

```
Wind applies → Position error grows → Position PID outputs velocity setpoint
→ Velocity PID outputs attitude setpoint (tilt angle)
→ Attitude PID adjusts motor speeds to achieve tilt
→ Thrust vector has horizontal component opposing wind
→ Position error reduces → setpoints reduce → new equilibrium
```

This is the **real-world significance** of the PID control theory from Task 2.
