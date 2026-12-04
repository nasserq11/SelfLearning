# 0001: Your decisions

Made in the planning conversation, December 2026. Everything else in the design must respect them.

1. **Models:** local AI models only. Read-only web reading is allowed.
2. **Growth:** born small, grows bigger. A small infant model earns bigger base models at developmental stages by passing milestone tests, and keeps its memories and personality.
3. **Learning:** it retrains itself every night automatically, behind safety gates with rollback. You approve only big steps (a new stage, a bigger brain, new kinds of sources or abilities). A calibration burn-in before the first automatic promotion is fine.
4. **Learns from:** conversations with you (several hours a day), its own practice and play, offline reading and read-only web. It should function and think for itself.
5. **Initiative:** it may message you any and all the time through self-hosted ntfy, learns when you answer and backs off instead of flooding you. No quiet hours unless you set them.
6. **Name:** the software and repo are SelfLearning. The AI picks its own name, and how it is referred to, as a recorded milestone at the child stage. Until then it is called SelfLearning.
7. **Sub-regions:** each region is built from smaller sub-units that do their own part, can be switched off one by one, differentiate as it grows, grow new specialists for new subjects and are pruned when unused.
8. **Hardware:** a separate PC (NVIDIA GPU with 12-16GB, exact model unknown, so 12GB first; 64GB+ RAM) is wiped and becomes a dedicated, always-on Proxmox server. Later growth means a GPU upgrade (for example a used RTX 3090 24GB) or a second GPU.
9. **Saving:** everything, including all research, is saved to this repo. Claude writes the code; you deploy it.
10. **Goals:** a thinking AI that is "kind of self-conscious", learning how AI works, an everyday assistant, and experiments with emergence.

Later answers:
- **Phone:** not decided yet, so both are supported. ntfy delivers directly to your own server by default; the iPhone relay through ntfy.sh is an optional switch.
- **Repo privacy:** the repo is private. Research, design, decisions, the signed constitution and milestones (including its name) are committed; memories, conversations and training data never are.
- **Hardware (4 December 2026):** the spare PC won't be used. SelfLearning gets a dedicated AI server, bought or rented (budget over $10,000). The recommended option is to buy a two-GPU server with two 48 GB RTX 6000 Ada cards. The choice between buying, a hybrid with nightly rented training, and renting full-time follows a test rental that measures the real models. Building pauses after M0 until then. Research: docs/research/hardware/.
