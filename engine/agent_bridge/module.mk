# SPDX-License-Identifier: GPL-3.0-or-later
# The agent bridge's objects, built into the SCUMM engine as its observer
# (engines/scumm/observer.h). tools/bootstrap links this directory into the
# ScummVM tree as engines/scumm/agent_bridge, and the engine's module.mk
# (patched) includes this file.
AGENT_BRIDGE_OBJS := \
	agent_bridge/agent_bridge.o \
	agent_bridge/bridge_commands.o \
	agent_bridge/bridge_input.o \
	agent_bridge/bridge_png.o \
	agent_bridge/bridge_screen.o \
	agent_bridge/bridge_sound.o \
	agent_bridge/bridge_state.o \
	agent_bridge/bridge_transport.o \
	agent_bridge/bridge_util.o
MODULE_OBJS += $(AGENT_BRIDGE_OBJS)

# Upstream code may warn; ours may not.
$(addprefix $(MODULE)/,$(AGENT_BRIDGE_OBJS)): CXXFLAGS += -Werror
