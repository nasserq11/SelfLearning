# SelfLearning

A brain-inspired AI that learns every night and grows up, running only on your own hardware: a Proxmox server with three VMs (brain, governor, sandbox), regions built from small sub-units on a NATS bus, local models served by llama.cpp's llama-server, and a nightly learning cycle that an independent governor tests before anything changes.

**Status:** planning done; building milestone M0 next.

- [The plan](docs/PLAN.md): what is being built and why, milestones and verification
- [The merged design](docs/design/README.md): the details behind the plan
- [Research](docs/research/README.md): everything researched while planning
- [Decisions](docs/decisions/README.md) and the [life record](docs/milestones.md)
