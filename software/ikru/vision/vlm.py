import re
import json

import ollama


class VLMClient:
    """
    On-demand Vision-Language Model interface for querying camera snapshots via Ollama.
    """

    def __init__(self, model="qwen3-vl:4b", keep_alive="30m"):
        self.model = model
        # Ollama unloads after 5 min by default; reloading this model cost ~10 s on the next question
        self.keep_alive = keep_alive

    def warm_up(self):
        """Loads the model at startup so the first camera question doesn't pay the ~6 s load."""
        try:
            ollama.generate(model=self.model, prompt="", keep_alive=self.keep_alive)
            print(f"[VLM] {self.model} loaded and kept warm ({self.keep_alive}).")
        except Exception as e:
            print(f"[VLM] Warm-up skipped ({e}).")

    def describe_scene(self, jpeg_bytes, custom_prompt=None, question=None):
        """
        Sends a single un-annotated JPEG snapshot to the local VLM.
        `question` is the user's own words: a generic description rarely contains the detail
        they asked about (e.g. how many fingers), so the VLM answers it first.
        Returns a concise 1-2 sentence description, or None if unavailable.
        """
        if not jpeg_bytes:
            return None

        ask_first = (
            f'The user asks: "{question}". First answer that exactly from the image '
            "(count carefully if it asks how many). Then, "
        ) if question else ""
        prompt = custom_prompt or ask_first + (
            "Describe what you see in the image in 1-2 short sentences. "
            "Focus on people, clothing colors, objects, and setting. Be factual and concise. "
            "There is a 5x5 white grid drawn over the image. Use this grid to estimate how close "
            "the main object/person is. If it takes up 1-2 squares, it is far. If it takes up 4-9 squares, "
            "it is medium distance. If it takes up 12+ squares, it is extremely close. Mention the estimated distance."
        )

        try:
            res = ollama.generate(
                model=self.model,
                prompt=prompt,
                images=[jpeg_bytes], keep_alive=self.keep_alive
            )
            return res.response.strip()
        except Exception as e:
            print(f"[VLM] Query failed: {e}")
            return None

    def list_objects(self, jpeg_bytes):
        """
        Asks the VLM for a one-sentence scene summary plus short object names,
        used by the autonomous world model to remember landmarks on the desk.
        Returns {"scene": str, "objects": [str, ...]} or None if unavailable.
        """
        if not jpeg_bytes:
            return None

        prompt = (
            "You are the eyes of a small desk robot. Ignore any grid lines drawn over the image. "
            'Reply ONLY with JSON: {"scene": "<one short sentence>", '
            '"objects": ["<up to 5 main objects, 1-2 words each>"]}'
        )

        try:
            res = ollama.generate(
                model=self.model,
                prompt=prompt,
                images=[jpeg_bytes], keep_alive=self.keep_alive,
                format="json",
            )
            raw = res.response.strip()
        except Exception as e:
            print(f"[VLM] Object query failed: {e}")
            return None

        data = None
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                try:
                    data = json.loads(match.group(0))
                except json.JSONDecodeError:
                    data = None
        if not isinstance(data, dict):
            return {"scene": raw[:200], "objects": []} if raw else None

        objects = data.get("objects") or []
        if isinstance(objects, str):
            objects = [o.strip() for o in objects.split(",")]
        objects = [str(o).strip() for o in objects if str(o).strip()][:5]
        return {"scene": str(data.get("scene", "")).strip(), "objects": objects}

    def classify_target(self, jpeg_bytes, target):
        """
        Object search: is the nearest object in front of the robot the `target`?
        Returns {"what": str, "match": bool, "confidence": float} or None.
        """
        if not jpeg_bytes:
            return None

        prompt = (
            f'You are the eyes of a small desk robot that is searching for: "{target}". '
            "The robot has stopped right in front of an obstacle. Ignore any grid lines drawn "
            "over the image. Look at the object nearest the camera (usually centre / bottom). "
            'Reply ONLY with JSON: {"what": "<1-3 word name of that nearest object>", '
            f'"match": <true if it is a {target}, else false>, '
            f'"confidence": <0.0-1.0 how sure you are that it is a {target}>}}'
        )

        try:
            res = ollama.generate(model=self.model, prompt=prompt, images=[jpeg_bytes], keep_alive=self.keep_alive, format="json")
            raw = res.response.strip()
        except Exception as e:
            print(f"[VLM] Target classification failed: {e}")
            return None

        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            try:
                data = json.loads(match.group(0)) if match else None
            except json.JSONDecodeError:
                data = None
        if not isinstance(data, dict):
            return None

        is_match = data.get("match", False)
        if isinstance(is_match, str):
            is_match = is_match.strip().lower() in ("true", "yes", "1")
        try:
            confidence = max(0.0, min(1.0, float(data.get("confidence", 1.0 if is_match else 0.0))))
        except (TypeError, ValueError):
            confidence = 1.0 if is_match else 0.0
        return {"what": str(data.get("what", "")).strip(), "match": bool(is_match), "confidence": confidence}
