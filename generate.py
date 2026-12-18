"""Generate text from your trained model on the command line.

    python generate.py --prompt "ROMEO:" --max-new-tokens 300

Author: Naveen Sharma (https://www.linkedin.com/in/naveen-sharma-6b5443164/)
"""

import argparse

from myllm.inference import LocalLLM

ap = argparse.ArgumentParser()
ap.add_argument("--checkpoint", default="checkpoints/model.pt",
                help="use checkpoints/demo.pt to try the bundled demo model")
ap.add_argument("--prompt", default="\n")
ap.add_argument("--max-new-tokens", type=int, default=300)
ap.add_argument("--temperature", type=float, default=0.8)
ap.add_argument("--top-k", type=int, default=50)
args = ap.parse_args()

llm = LocalLLM(args.checkpoint)
print(args.prompt + llm.generate(args.prompt, args.max_new_tokens, args.temperature, args.top_k))
