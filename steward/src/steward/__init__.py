"""SelfLearning gpu-steward: a root systemd service in the brain VM (docs/design/stack.md).

It is the only thing that switches the GPU between day, drain, train, eval and safe
modes, and it runs only governor-signed jobs. The code arrives in milestone M4b; this
package exists in M0 so the uv workspace resolves.
"""
