# Deliverable 1 — SITL Concepts
**UAV Design & Simulation Internship | Task 3 | Maincrafts Technology**

---

## What is SITL?

**SITL** stands for **Software In The Loop**. It is a simulation methodology in which the actual autopilot firmware — in our case, PX4 — is compiled and executed as a normal process on a desktop or laptop computer. Instead of communicating with real hardware sensors and actuators, the firmware exchanges data with a physics simulator (Gazebo) that models the drone's body, aerodynamics, and environment.

The name "In The Loop" refers to closing the control loop entirely in software: sensor readings are simulated, the controller runs its algorithms, and the resulting motor commands are fed back into the physics engine rather than into real motors.

```
┌─────────────────────────────────────────────────────────┐
│                    SITL Closed Loop                      │
│                                                          │
│  ┌──────────┐   Simulated    ┌──────────────────────┐   │
│  │   PX4    │◄── Sensor ────│   Gazebo Physics     │   │
│  │ Firmware │    Data        │   Simulator          │   │
│  │          │── Motor PWM ──►│  (drone body, world) │   │
│  └──────────┘                └──────────────────────┘   │
│        ▲▼                                                │
│  ┌──────────────┐                                        │
│  │QGroundControl│  (monitor, command, log)               │
│  └──────────────┘                                        │
└─────────────────────────────────────────────────────────┘
```

### SITL Allows:

1. **Running drone software without real hardware** — No Pixhawk, no motors, no frame required
2. **Testing algorithms safely** — A software crash resets in seconds with no physical damage
3. **Simulating real-world conditions** — Wind, turbulence, GPS loss, sensor noise can all be injected

---

## Difference Between SITL and a Real Drone

### Real Drone System Architecture

On a real drone, the data flow is:

```
Physical World → Real Sensors → Pixhawk (PX4) → ESCs → Motors → Propellers → Lift
                     ↑                                                   ↓
               (IMU, GPS,                                          (actual flight)
               barometer,
               magnetometer)
```

### SITL Architecture

In SITL, the physics and sensors are replaced by the Gazebo simulator:

```
Gazebo Physics → Simulated Sensors → PX4 (on PC) → Simulated PWM → Gazebo Motors
      ↑                                                                    ↓
(virtual world,                                                    (virtual flight,
 gravity,                                                           Gazebo renders
 aerodynamics)                                                      drone moving)
```

### Side-by-Side Comparison

| Aspect | SITL Simulation | Real Drone |
|--------|----------------|------------|
| **Hardware needed** | PC only | Pixhawk, frame, ESCs, motors, battery, props |
| **Crash consequence** | Instant restart, zero cost | Physical damage, expensive repair |
| **Cost to operate** | Free | Battery wear, maintenance, risk of loss |
| **Setup time** | ~5 minutes (after install) | Pre-flight checks, transport, field setup |
| **Weather dependency** | None — fully indoor | Wind, rain, temperature affect flight |
| **Sensor data** | Idealized (can add noise) | Real noise, interference, calibration drift |
| **Repeatability** | Exact same run every time | Never exactly repeatable |
| **Algorithm iteration** | Instant test → crash → fix → retest | Dangerous, slow cycle |
| **Scalability** | Multiple drones in same sim | One drone per test |
| **Regulatory compliance** | No permits needed | May require airspace approval |

### Key Insight

> The PX4 firmware code that runs in SITL is **the same binary** (or same source) that runs on real Pixhawk hardware. This is the power of SITL: when your algorithm works in simulation, deploying to the real drone is a matter of hardware configuration, not software changes.

---

## Role of Each Tool in the Ecosystem

### 1. PX4 Autopilot — The Brain

PX4 is an **open-source flight control firmware** originally developed at ETH Zurich and now maintained by Dronecode Foundation. It is the most widely used professional-grade autopilot software in the world.

**In the simulation:**
- Runs on your PC as a native Linux process
- Receives simulated sensor data from Gazebo via a shared-memory bridge or UDP
- Executes full state estimation, control loops, and safety logic
- Outputs motor commands back to Gazebo
- Exposes a MAVLink interface for QGroundControl to connect

**Key responsibilities:**
- EKF2 state estimator (fuses IMU + GPS + baro into position/velocity/attitude)
- Cascaded PID controllers (position → attitude → rate)
- Flight mode management (stabilized, position, mission, RTL)
- Safety systems (geofence, battery failsafe, RC loss failsafe)

### 2. Gazebo Simulator — The Body and World

Gazebo is an **open-source 3D robotics simulator** developed by Open Robotics. It uses the **ODE or Bullet physics engine** to realistically model rigid body dynamics.

**In the simulation:**
- Renders the drone model (x500 quadcopter, plane, etc.) in a 3D world
- Computes aerodynamic forces, gravity, motor thrust from PWM inputs
- Generates synthetic sensor readings (IMU acceleration/gyro, GPS lat/lon/alt, barometer pressure)
- Sends sensor data to PX4 at the correct update rates (IMU @ 1000Hz, GPS @ 10Hz, etc.)
- Provides visual feedback of drone position and attitude

**Why Gazebo?**
It is the industry-standard simulator used by NASA, DARPA, major robotics companies, and academic research. Skills learned in Gazebo transfer directly to real robotics deployments.

### 3. QGroundControl — Mission Control

QGroundControl (QGC) is the **ground station application** used to monitor and control PX4-based drones, both in simulation and in real flights.

**In the simulation:**
- Connects to PX4's MAVLink stream over UDP (default port 14550)
- Displays real-time telemetry: altitude, speed, battery, GPS position, attitude
- Allows arming/disarming and mode switching via GUI
- Enables mission planning with waypoints on a map
- Downloads and visualizes flight logs (`.ulg` format) after the flight

**QGC is the same tool** used by professional drone operators worldwide, making this internship training directly transferable to industry roles.

---

## Summary

The three tools work together as a complete simulation ecosystem:

```
┌─────────────────────────────────────────────────────────────────┐
│                                                                  │
│   QGroundControl          PX4 Autopilot          Gazebo          │
│   ─────────────           ─────────────          ───────         │
│   • Human interface   ↔   • Control logic    ↔   • Physics       │
│   • Telemetry view        • State estimator      • 3D world      │
│   • Mission planner       • Safety systems       • Sensor sim    │
│   • Log analysis          • Flight modes         • Visualization │
│                                                                  │
│         Ground Station  ←——MAVLink——→  Autopilot ←——UDP——→ Sim   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

Together, they replicate the full operational stack of a professional drone system — without a single physical component.
