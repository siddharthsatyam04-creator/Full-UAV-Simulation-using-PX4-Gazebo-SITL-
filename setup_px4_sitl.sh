#!/usr/bin/env bash
# =============================================================================
# PX4 SITL + Gazebo Setup Script
# Maincrafts Technology — UAV Design & Simulation Internship, Task 3
# Compatible with: Ubuntu 22.04 LTS
# =============================================================================

set -e  # Exit immediately on error

# ── Colors ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ── Header ────────────────────────────────────────────────────────────────────
echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${CYAN}║   Maincrafts Technology — UAV Internship Task 3 Setup   ║${NC}"
echo -e "${CYAN}║            PX4 SITL + Gazebo Installer                  ║${NC}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""

# ── Check OS ──────────────────────────────────────────────────────────────────
if [[ "$(lsb_release -rs 2>/dev/null)" != "22.04" ]]; then
    echo -e "${YELLOW}⚠️  Warning: This script is tested on Ubuntu 22.04.${NC}"
    echo -e "${YELLOW}   Detected: $(lsb_release -ds 2>/dev/null || echo 'Unknown OS')${NC}"
    read -p "Continue anyway? (y/N): " confirm
    [[ "$confirm" == "y" || "$confirm" == "Y" ]] || exit 1
fi

# ── Helper Functions ──────────────────────────────────────────────────────────
step() { echo -e "\n${BLUE}──────────────────────────────────────────${NC}"; \
         echo -e "${BLUE}► $1${NC}"; }
ok()   { echo -e "${GREEN}  ✅ $1${NC}"; }
warn() { echo -e "${YELLOW}  ⚠️  $1${NC}"; }
fail() { echo -e "${RED}  ❌ $1${NC}"; exit 1; }

# ── Step 1: System Dependencies ───────────────────────────────────────────────
step "Step 1/6: Updating system and installing dependencies"

sudo apt-get update -qq
sudo apt-get install -y -qq \
    git curl wget python3 python3-pip cmake build-essential \
    ninja-build exiftool astyle shellcheck \
    libxml2-utils libxml2-dev xsltproc python3-jinja2 \
    libfuse2 gstreamer1.0-plugins-bad gstreamer1.0-libav \
    gstreamer1.0-gl libgstreamer-plugins-base1.0-dev

ok "System dependencies installed"

# ── Step 2: Clone PX4 ─────────────────────────────────────────────────────────
step "Step 2/6: Cloning PX4 Autopilot repository"

PX4_DIR="$HOME/PX4-Autopilot"

if [ -d "$PX4_DIR" ]; then
    warn "PX4-Autopilot already exists at $PX4_DIR"
    read -p "  Reinstall? This will delete the existing directory (y/N): " reinstall
    if [[ "$reinstall" == "y" || "$reinstall" == "Y" ]]; then
        rm -rf "$PX4_DIR"
    else
        ok "Skipping PX4 clone — using existing directory"
    fi
fi

if [ ! -d "$PX4_DIR" ]; then
    git clone https://github.com/PX4/PX4-Autopilot.git --recursive "$PX4_DIR"
    ok "PX4 Autopilot cloned to $PX4_DIR"
fi

# ── Step 3: PX4 Dependencies ──────────────────────────────────────────────────
step "Step 3/6: Installing PX4 build dependencies"

cd "$PX4_DIR"
bash ./Tools/setup/ubuntu.sh --no-nuttx --no-sim-tools
ok "PX4 dependencies installed"

# ── Step 4: Install Gazebo Harmonic ───────────────────────────────────────────
step "Step 4/6: Installing Gazebo Harmonic"

if ! command -v gz &> /dev/null; then
    sudo curl https://packages.osrfoundation.org/gazebo.gpg \
        --output /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg

    echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] \
        http://packages.osrfoundation.org/gazebo/ubuntu-stable \
        $(lsb_release -cs) main" | \
        sudo tee /etc/apt/sources.list.d/gazebo-stable.list > /dev/null

    sudo apt-get update -qq
    sudo apt-get install -y gz-harmonic
    ok "Gazebo Harmonic installed"
else
    ok "Gazebo already installed: $(gz --version 2>/dev/null | head -1)"
fi

# ── Step 5: Install Python Tools ──────────────────────────────────────────────
step "Step 5/6: Installing Python tools (MAVSDK, empy, etc.)"

pip3 install --upgrade pip --quiet
pip3 install --quiet \
    mavsdk \
    empy==3.3.4 \
    pyros-genmsg \
    packaging \
    numpy \
    matplotlib \
    pymavlink

ok "Python tools installed"

# ── Step 6: Install QGroundControl ────────────────────────────────────────────
step "Step 6/6: Downloading QGroundControl"

QGC_PATH="$HOME/QGroundControl.AppImage"

if [ ! -f "$QGC_PATH" ]; then
    echo "  📥 Downloading QGroundControl AppImage..."
    wget -q --show-progress \
        "https://d176tv9ibo4jno.cloudfront.net/latest/QGroundControl.AppImage" \
        -O "$QGC_PATH"
    chmod +x "$QGC_PATH"
    ok "QGroundControl downloaded to $QGC_PATH"
else
    ok "QGroundControl already exists at $QGC_PATH"
fi

# ── Build Test ─────────────────────────────────────────────────────────────────
step "Building PX4 SITL (first build — may take 5-10 minutes)"

cd "$PX4_DIR"
make px4_sitl_default 2>&1 | tail -5

ok "PX4 SITL build complete"

# ── Summary ───────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║              ✅ Setup Complete!                          ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${CYAN}Next Steps:${NC}"
echo ""
echo -e "  ${YELLOW}1. Start PX4 SITL with Gazebo:${NC}"
echo -e "     cd ~/PX4-Autopilot"
echo -e "     make px4_sitl gz_x500"
echo ""
echo -e "  ${YELLOW}2. Open QGroundControl (new terminal):${NC}"
echo -e "     ~/QGroundControl.AppImage"
echo ""
echo -e "  ${YELLOW}3. Run basic flight script:${NC}"
echo -e "     python3 scripts/basic_flight.py"
echo ""
echo -e "  ${YELLOW}4. Run mini project mission:${NC}"
echo -e "     python3 scripts/stable_hover_mission.py"
echo ""
echo -e "${BLUE}Documentation: docs/ | Deliverables: deliverables/${NC}"
echo ""
