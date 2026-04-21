# Deliverable 4 — PX4 Flight Controller Architecture
**UAV Design & Simulation Internship | Task 3 | Maincrafts Technology**

---

## Overview

PX4's flight control architecture follows a **modular, layered pipeline** that transforms high-level human commands (e.g., "fly to position X,Y,Z") into individual motor PWM signals in milliseconds. Understanding this pipeline connects the theoretical PID knowledge from Task 2 to the real-world implementation inside PX4.

---

## Full Control Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         PX4 CONTROL PIPELINE                            │
│                                                                          │
│  SENSORS                                                                 │
│  ┌────────┐ ┌────────┐ ┌────────┐ ┌──────────┐                         │
│  │  IMU   │ │  GPS   │ │  Baro  │ │  Magnet. │  ← Raw sensor data      │
│  └───┬────┘ └───┬────┘ └───┬────┘ └────┬─────┘                         │
│      └──────────┴──────────┴───────────┘                                │
│                         ↓                                                │
│  STATE ESTIMATION                                                        │
│  ┌─────────────────────────────┐                                        │
│  │   EKF2 (Extended Kalman     │  ← Fuses all sensors                   │
│  │   Filter)                   │    Outputs: position, velocity,        │
│  └──────────────┬──────────────┘    attitude, angular rate              │
│                 ↓                                                        │
│  OUTER CONTROL LOOP (~50 Hz)                                            │
│  ┌─────────────────────────────┐                                        │
│  │   Position Controller       │  ← Input: desired XYZ position         │
│  │   (mc_pos_control)          │    Output: desired pitch/roll angles    │
│  └──────────────┬──────────────┘                                        │
│                 ↓                                                        │
│  MIDDLE LOOP (~250 Hz)                                                  │
│  ┌─────────────────────────────┐                                        │
│  │   Attitude Controller       │  ← Input: desired attitude              │
│  │   (mc_att_control)          │    Output: desired angular rates        │
│  └──────────────┬──────────────┘                                        │
│                 ↓                                                        │
│  INNER LOOP (~1000 Hz)                                                  │
│  ┌─────────────────────────────┐                                        │
│  │   Rate Controller           │  ← Input: desired angular rates         │
│  │   (mc_rate_control)         │    Output: torque commands (N·m)        │
│  └──────────────┬──────────────┘                                        │
│                 ↓                                                        │
│  OUTPUT                                                                  │
│  ┌─────────────────────────────┐                                        │
│  │   Control Allocator / Mixer │  ← Maps thrust + torques to            │
│  │                             │    individual motor throttle %          │
│  └──────────────┬──────────────┘                                        │
│                 ↓                                                        │
│  ┌────┐  ┌────┐  ┌────┐  ┌────┐                                        │
│  │ESC1│  │ESC2│  │ESC3│  │ESC4│   ← PWM signals to each motor          │
│  └────┘  └────┘  └────┘  └────┘                                        │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## How Sensor Data is Used

### 1. IMU (Inertial Measurement Unit)
The IMU contains an **accelerometer** and **gyroscope**:

- **Accelerometer** measures linear acceleration in X, Y, Z axes (includes gravity)
- **Gyroscope** measures angular rotation rates (roll rate, pitch rate, yaw rate)

**Usage in PX4:**
- Gyro data feeds directly into the **Rate Controller** (fastest loop, ~1000 Hz)
- Accelerometer + gyro together feed the **EKF2** for attitude estimation
- Short-term position dead-reckoning between GPS updates

### 2. GPS
- Provides absolute position (latitude, longitude, altitude) at ~10 Hz
- Provides velocity vector (ground speed + direction)

**Usage in PX4:**
- EKF2 uses GPS to correct position drift from IMU integration
- Position Controller uses GPS-estimated XYZ position to calculate position error

### 3. Barometer
- Measures atmospheric pressure → converted to altitude estimate

**Usage in PX4:**
- EKF2 fuses baro altitude with GPS altitude for robust height estimation
- Used when GPS vertical accuracy is poor
- Altitude hold in "Altitude" flight mode uses this primarily

### 4. Magnetometer (Compass)
- Measures Earth's magnetic field to determine heading (yaw)

**Usage in PX4:**
- Feeds yaw estimate into EKF2
- Critical for position hold — without correct yaw, GPS position corrections apply in the wrong direction

---

## How PID from Task 2 is Applied

In Task 2, you studied single-loop PID control. PX4 uses a **cascaded (nested) PID architecture** with three loops running at different speeds:

### Cascade Structure

```
POSITION ERROR (meters)
        │
        ▼  [Position P controller — typically P-only outer loop]
VELOCITY SETPOINT (m/s)
        │
        ▼  [Velocity PID — generates attitude angle commands]
ATTITUDE ERROR (degrees)
        │
        ▼  [Attitude P controller]
RATE SETPOINT (deg/s)
        │
        ▼  [Rate PID — fastest, most critical loop]
TORQUE COMMAND (N·m)
        │
        ▼
MOTOR PWM OUTPUT
```

### Why Cascaded?

A single PID from position to motor is too slow and unstable. By nesting faster inner loops:

1. The **rate loop** (1000 Hz) handles rapid disturbances — gust of wind changes angular rate in milliseconds
2. The **attitude loop** (250 Hz) maintains the desired tilt angle
3. The **position loop** (50 Hz) slowly guides the drone to the correct GPS location

Each inner loop runs fast enough to appear "instantaneous" to the outer loop — this is called **separation of timescales** and is a fundamental principle in control theory.

### PID Tuning Analogy from Task 2

| Task 2 Concept | PX4 Application |
|---------------|-----------------|
| P gain | Rate controller P-gain (direct response to gyro error) |
| I gain | Rate controller I-gain (eliminates steady-state drift) |
| D gain | Rate controller D-gain (damps oscillations) |
| Oscillation | Overshoot visible in attitude step response |
| Steady-state error | Corrected by I-gain accumulation |

---

## How Commands Reach the Motors

### Step-by-Step Signal Path

**1. Pilot/Mission Input** (e.g., "Takeoff to 10m in Position Mode")

```
QGroundControl → MAVLink → PX4 commander module
```

**2. Commander sets flight mode and target position**

```
commander → navigator (generates setpoints) → mc_pos_control
```

**3. Position Controller generates attitude command**

```python
# Simplified logic:
pos_error = desired_position - current_position   # meters
vel_setpoint = Kp_pos * pos_error                  # m/s
att_setpoint = Kp_vel * (vel_setpoint - current_velocity)  # radians
```

**4. Attitude Controller generates rate command**

```python
rate_setpoint = Kp_att * (att_setpoint - current_attitude)  # rad/s
```

**5. Rate Controller generates torque command**

```python
torque = Kp_rate * error + Ki_rate * integral + Kd_rate * derivative
```

**6. Control Allocator maps torque → motor throttles**

For a quadcopter X-frame:
```
Motor 1 (Front-Right): throttle = T/4 + τ_roll/4 - τ_pitch/4 - τ_yaw/4
Motor 2 (Rear-Left):   throttle = T/4 - τ_roll/4 + τ_pitch/4 - τ_yaw/4
Motor 3 (Front-Left):  throttle = T/4 - τ_roll/4 - τ_pitch/4 + τ_yaw/4
Motor 4 (Rear-Right):  throttle = T/4 + τ_roll/4 + τ_pitch/4 + τ_yaw/4
```
Where T = total thrust, τ = torque in each axis

**7. PWM output to ESCs**

```
PWM 1000μs = 0% throttle
PWM 1500μs = 50% throttle
PWM 2000μs = 100% throttle
```

ESCs convert PWM signals to 3-phase AC voltage driving the brushless motors.

---

## PX4 uORB Message Bus

All modules in PX4 communicate via a publish-subscribe middleware called **uORB** (micro Object Request Broker):

```
EKF2          publishes: vehicle_local_position, vehicle_attitude
mc_pos_control subscribes: vehicle_local_position
               publishes:  vehicle_attitude_setpoint
mc_att_control subscribes: vehicle_attitude_setpoint, vehicle_attitude
               publishes:  vehicle_rates_setpoint
mc_rate_control subscribes: vehicle_rates_setpoint, vehicle_angular_velocity
                publishes:  actuator_controls
mixer          subscribes: actuator_controls
               publishes:  actuator_outputs (PWM values)
```

This decoupled architecture means modules can be independently replaced, tested, or upgraded without modifying the rest of the system.

---

## Summary Flow

```
Sensors → EKF2 (State Estimation) → Position PID → Attitude PID → Rate PID → Mixer → Motors
```

Every millisecond, this loop runs continuously — reading the physical world, computing errors, calculating corrections, and adjusting motor speeds to maintain the desired flight state. This is the heart of every modern autonomous drone.
