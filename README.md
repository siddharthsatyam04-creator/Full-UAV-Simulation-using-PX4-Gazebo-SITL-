# 🚁 UAV Design & Simulation Internship — Task 3

> **Full UAV Simulation using PX4 + Gazebo (SITL)**  
> *Maincrafts Technology | Internship Program*

![PX4](https://img.shields.io/badge/PX4-Autopilot-blue?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZD0iTTEyIDJMMiA3bDEwIDUgMTAtNS0xMC01ek0yIDE3bDEwIDUgMTAtNS0xMC01LTEwIDV6TTIgMTJsMTAgNSAxMC01LTEwLTUtMTAgNXoiLz48L3N2Zz4=)
![Gazebo](https://img.shields.io/badge/Gazebo-Simulator-orange?style=for-the-badge)
![Ubuntu](https://img.shields.io/badge/Ubuntu-22.04-E95420?style=for-the-badge&logo=ubuntu&logoColor=white)
![ROS2](https://img.shields.io/badge/ROS2-Humble-22314E?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

---

## 📋 Table of Contents

- [Objective](#-objective)
- [Deliverable 1 — SITL Concepts](#-deliverable-1--sitl-concepts)
- [Deliverable 2 — Installation & Setup](#-deliverable-2--installation--setup)
- [Deliverable 3 — First Flight Simulation](#-deliverable-3--first-flight-simulation)
- [Deliverable 4 — Flight Controller Architecture](#-deliverable-4--flight-controller-architecture)
- [Deliverable 5 — Flight Modes Comparison](#-deliverable-5--flight-modes-comparison)
- [Deliverable 6 — Telemetry & Log Analysis](#-deliverable-6--telemetry--log-analysis)
- [Deliverable 7 — Mini Project (Stable Hover)](#-deliverable-7--mini-project-stable-hover--controlled-movement)
- [Industry Connection](#-industry-connection)
- [Resources](#-resources)

---

## 🎯 Objective

This task transitions interns from theoretical UAV knowledge to **real-world UAV system simulation** used in the industry. By the end of this task, you will:

| Goal | Description |
|------|-------------|
| 🛠️ Setup | Configure a real drone simulation environment (industry standard) |
| 🖥️ SITL | Run a virtual quadcopter using PX4 Software In The Loop |
| 🧠 Architecture | Understand flight controller architecture end-to-end |
| ✈️ Flight Ops | Perform basic operations: takeoff, hover, landing |
| 📊 Telemetry | Analyze real-time telemetry data and flight logs |

---

## 📘 Deliverable 1 — SITL Concepts

> **See full document:** [`deliverables/D1_SITL_Concepts.md`](deliverables/D1_SITL_Concepts.md)

### What is SITL?

**SITL (Software In The Loop)** is a simulation technique that runs the actual drone flight controller software on a regular computer — without any physical hardware. The flight controller firmware (PX4) runs natively on the PC, while a physics simulator (Gazebo) models the drone's body and environment.

```
[PX4 Firmware] ←—MAVLink—→ [Gazebo Physics Sim] ←—renders—→ [3D Drone Model]
       ↑                                                              ↓
[QGroundControl GCS] ←—————————— Telemetry / Commands ——————————————→
```

### SITL vs Real Drone

| Aspect | SITL Simulation | Real Drone |
|--------|----------------|------------|
| **Hardware** | None required | Flight controller, motors, ESCs, frame |
| **Risk** | Zero — crashes are free | Costly damage, safety hazard |
| **Cost** | Free (software only) | $500–$5000+ depending on drone |
| **Iteration speed** | Instant restart | Battery recharge, repairs |
| **Environment** | Fully controlled & repeatable | Weather-dependent, unpredictable |
| **Sensor data** | Simulated / ideal | Real-world noise and interference |
| **Algorithm testing** | Safe, unlimited retries | Dangerous for untested code |
| **Logging** | Complete, lossless | Hardware-limited |

### Roles of Each Tool

#### 1. PX4 Autopilot
- The **brain** of the drone — open-source flight controller firmware
- Runs on real hardware (Pixhawk) OR in SITL mode on a PC
- Handles: state estimation, PID control loops, flight modes, safety logic
- Communicates via **MAVLink protocol**

#### 2. Gazebo Simulator
- A **3D physics engine** that simulates the drone's physical world
- Models: aerodynamics, gravity, motor thrust, collisions, sensors (IMU, GPS, barometer)
- Provides realistic visual and physical feedback to PX4 as if it were real hardware

#### 3. QGroundControl (QGC)
- The **ground station software** — your mission control interface
- Used to: arm/disarm, set flight modes, upload missions, monitor telemetry, download logs
- Connects to PX4 (real or SITL) via MAVLink over UDP

---

## 🔧 Deliverable 2 — Installation & Setup

> **See full guide:** [`deliverables/D2_Installation_Guide.md`](deliverables/D2_Installation_Guide.md)  
> **Setup script:** [`scripts/setup_px4_sitl.sh`](scripts/setup_px4_sitl.sh)

### Prerequisites

- Ubuntu 22.04 LTS (recommended) or WSL2 on Windows
- Minimum: 8GB RAM, i5/Ryzen 5, 20GB free storage
- Recommended: 16GB RAM for smooth Gazebo simulation

### Quick Start

```bash
# Clone this repository
git clone https://github.com/YOUR_USERNAME/uav-sitl-internship.git
cd uav-sitl-internship

# Run the automated setup script
chmod +x scripts/setup_px4_sitl.sh
./scripts/setup_px4_sitl.sh

# Launch PX4 SITL with Gazebo
cd ~/PX4-Autopilot
make px4_sitl gz_x500
```

### Expected Output After Setup

```
✅ Gazebo opens with quadcopter (x500) model loaded
✅ PX4 console shows: "commander: Armed" after arming
✅ QGroundControl connects automatically via UDP port 14550
```

---

## ✈️ Deliverable 3 — First Flight Simulation

> **See full guide:** [`deliverables/D3_First_Flight.md`](deliverables/D3_First_Flight.md)

### Basic Flight Command Flow

```bash
# In PX4 shell — basic manual SITL commands
pxh> commander takeoff          # Arms + takes off to default altitude
pxh> commander land             # Initiates landing sequence

# Using MAVLink shell for more control:
pxh> param set MIS_TAKEOFF_ALT 5.0    # Set takeoff altitude to 5m
```

### Using Python + MAVSDK for Scripted Flight

```python
# scripts/basic_flight.py
import asyncio
from mavsdk import System

async def run():
    drone = System()
    await drone.connect(system_address="udp://:14540")

    print("Waiting for drone to connect...")
    async for state in drone.core.connection_state():
        if state.is_connected:
            print("Connected!")
            break

    print("Arming drone...")
    await drone.action.arm()

    print("Taking off...")
    await drone.action.takeoff()
    await asyncio.sleep(5)

    print("Hovering at 5m...")
    await asyncio.sleep(10)

    print("Landing...")
    await drone.action.land()

asyncio.run(run())
```

### What to Observe

| Observable | What It Means |
|-----------|---------------|
| Motor activation | ESC PWM signals sent — rotors spin up |
| Drone lift behavior | Thrust > weight: vertical acceleration begins |
| Stability during hover | PID controllers maintaining attitude setpoints |
| Sensor readings | IMU, baro, GPS all providing state feedback |

---

## 🧠 Deliverable 4 — Flight Controller Architecture

> **See full document:** [`deliverables/D4_Flight_Controller_Architecture.md`](deliverables/D4_Flight_Controller_Architecture.md)

### PX4 Control Pipeline

```
Sensors (IMU/GPS/Baro)
        ↓
State Estimation (EKF2)     ← fuses all sensor data into position/velocity/attitude
        ↓
Position Controller         ← outer loop: XYZ error → attitude setpoints
        ↓
Attitude & Rate Controller  ← inner loop: attitude error → angular rate commands (PID)
        ↓
Control Allocation / Mixer  ← maps thrust/torque to individual motor PWM signals
        ↓
Motor Output (ESC/PWM)
```

### How PID from Task 2 Applies Here

PX4 uses **cascaded PID controllers**:

1. **Outer loop (Position PID):** Takes GPS/position error → outputs desired pitch/roll angles
2. **Inner loop (Attitude PID):** Takes attitude error → outputs motor torque commands
3. **Rate loop (Gyro PID):** Takes angular rate error → fastest loop (~250Hz)

```
Desired Position
       ↓ [Position PID]
Desired Attitude
       ↓ [Attitude PID]  
Desired Angular Rate
       ↓ [Rate PID]
Motor PWM Outputs
```

---

## 🔀 Deliverable 5 — Flight Modes Comparison

> **See full document:** [`deliverables/D5_Flight_Modes.md`](deliverables/D5_Flight_Modes.md)

| Flight Mode | Stabilization | Position Hold | Pilot Input Controls | Use Case |
|-------------|:-------------:|:-------------:|---------------------|----------|
| **Manual** | ❌ None | ❌ None | Raw motor mixing | Expert pilots, aerobatics |
| **Stabilized** | ✅ Attitude | ❌ None | Angle + thrust | Manual flight with self-leveling |
| **Altitude** | ✅ Attitude | ✅ Altitude only | Angle + climb rate | Smooth altitude holds |
| **Position** | ✅ Full | ✅ XYZ GPS hold | Velocity in XY | Beginner friendly, photography |
| **Mission** | ✅ Full | ✅ Autonomous | None (autonomous) | Waypoint missions |
| **Return (RTL)** | ✅ Full | ✅ Autonomous | None (emergency) | Auto return to home |

---

## 📊 Deliverable 6 — Telemetry & Log Analysis

> **See full document:** [`deliverables/D6_Telemetry_Analysis.md`](deliverables/D6_Telemetry_Analysis.md)

### Key Telemetry Channels

```
Altitude (m)       → barometer + GPS fusion
Speed (m/s)        → GPS ground speed + optical flow
Battery (%)        → voltage sag model
Orientation        → roll, pitch, yaw (quaternion → Euler)
```

### Log Analysis in QGroundControl

1. Open QGC → **Analyze** → **Log Download**
2. Select `.ulg` log file from PX4
3. Key plots to examine:
   - `vehicle_local_position.z` — altitude over time
   - `vehicle_attitude.roll / .pitch` — stability analysis
   - `actuator_outputs.output[0-3]` — motor balance check

---

## 🏆 Deliverable 7 — Mini Project: Stable Hover + Controlled Movement

> **See full document:** [`deliverables/D7_Mini_Project.md`](deliverables/D7_Mini_Project.md)  
> **Mission script:** [`scripts/stable_hover_mission.py`](scripts/stable_hover_mission.py)

### Mission Profile

```
[GND] → Takeoff → Climb to 10m → Hover 15s → Move Forward 20m → Return → Land [GND]
```

### Advanced Challenge: Wind Disturbance

```bash
# Inject wind in Gazebo via plugin parameter
gz topic -t /world/default/wind -m gz.msgs.Wind \
  -p "linear_velocity: {x: 5.0, y: 0.0, z: 0.0}"
```

Observe how PX4's **EKF2 + Position PID** corrects for the disturbance and maintains the setpoint.

---

## 🏭 Industry Connection

This exact simulation stack is used in production by:

| Industry | Application |
|----------|-------------|
| 🚀 Drone Startups | Pre-flight algorithm validation |
| 🪖 Defense UAV | Safe testing of autonomous navigation |
| 📦 Delivery Drones | Route planning & obstacle avoidance |
| 🌾 Agricultural UAVs | Spray pattern optimization |
| 🔬 Research Labs | Control algorithm development |

### Why Simulation Before Deployment?

**Cost:** A single real-drone crash can cost $1,000–$50,000+ in repairs. SITL crashes cost nothing.

**Safety:** Testing autonomous behaviors on real hardware risks injury to people and property. Simulation allows unlimited unsafe scenarios.

**Repeatability:** The same simulated environment can be replicated exactly — critical for debugging edge-case behaviors.

**Speed:** Full mission testing in simulation takes minutes vs. hours of field operations setup.

---

## 📚 Resources

| Resource | Link |
|----------|------|
| PX4 Official Docs | [docs.px4.io](https://docs.px4.io) |
| Gazebo Simulator | [gazebosim.org](https://gazebosim.org) |
| QGroundControl | [qgroundcontrol.com](https://qgroundcontrol.com) |
| MAVSDK Python | [mavsdk.mavlink.io](https://mavsdk.mavlink.io) |
| MAVLink Protocol | [mavlink.io](https://mavlink.io) |
| PX4 YouTube Channel | [@PX4Autopilot](https://www.youtube.com/@PX4Autopilot) |

---

## 📁 Repository Structure

```
uav-sitl-internship/
├── README.md                          ← This file (main overview)
├── deliverables/
│   ├── D1_SITL_Concepts.md            ← Deliverable 1: SITL theory
│   ├── D2_Installation_Guide.md       ← Deliverable 2: Setup steps
│   ├── D3_First_Flight.md             ← Deliverable 3: Flight guide
│   ├── D4_Flight_Controller_Architecture.md  ← Deliverable 4: Architecture
│   ├── D5_Flight_Modes.md             ← Deliverable 5: Modes table
│   ├── D6_Telemetry_Analysis.md       ← Deliverable 6: Log analysis
│   └── D7_Mini_Project.md             ← Deliverable 7: Hover mission
├── scripts/
│   ├── setup_px4_sitl.sh              ← Automated install script
│   ├── basic_flight.py                ← MAVSDK basic flight
│   └── stable_hover_mission.py        ← Full mission script
└── docs/
    └── architecture_diagrams.md       ← PX4 control loop diagrams
```

---

*Maincrafts Technology — UAV Design & Simulation Internship Program*  
*Contact: hr@maincrafts.com | www.maincrafts.com*
