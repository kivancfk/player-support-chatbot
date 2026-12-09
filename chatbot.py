"""Run a Turkish player support chat using OpenRouter or local Ollama."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from dataclasses import dataclass, replace
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from prompts import CHAT_VARIANTS, POLICY_GUIDED, system_prompt
from support_policy import IDENTIFIERS, SENSITIVE, TOPICS, SupportPolicy, normalized

ENDPOINTS = {
    "openrouter": "https://openrouter.ai/api/v1/chat/completions",
    "ollama": "http://127.0.0.1:11434/v1/chat/completions",
}


class ChatError(Exception):
    """A model call failed, so there is no answer to add to the chat."""


@dataclass(frozen=True)
class Reply:
    text: str
    latency_ms: int
    usage: dict
    model: str | None
    finish_reason: str | None
    request_id: str | None
    source: str = "model"


class ChatClient:
    def __init__(self, args: argparse.Namespace):
        self.provider = args.provider
        self.model = args.model
        self.temperature = args.temperature
        self.max_tokens = args.max_tokens
        self.key = os.getenv("OPENROUTER_API_KEY", "").strip()
        if self.provider == "openrouter" and not self.key:
            raise ChatError("Önce OPENROUTER_API_KEY ortam değişkenini ayarlayın.")

    def complete(self, messages: list[dict[str, str]]) -> Reply:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "stream": False,
        }
        headers = {"Content-Type": "application/json"}
        if self.provider == "openrouter":
            headers["Authorization"] = f"Bearer {self.key}"

        request = Request(
            ENDPOINTS[self.provider],
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        started = time.perf_counter()
        try:
            with urlopen(request, timeout=90) as response:
                data = json.load(response)
            choice = data["choices"][0]
            text = choice["message"]["content"].strip()
        except HTTPError as exc:
            raise ChatError(f"Model isteği başarısız oldu (HTTP {exc.code}).") from exc
        except (URLError, TimeoutError) as exc:
            raise ChatError("Model servisine ulaşılamadı. Bağlantıyı kontrol edin.") from exc
        except (ValueError, TypeError, AttributeError, KeyError, IndexError) as exc:
            raise ChatError("Model servisi geçerli bir sohbet yanıtı döndürmedi.") from exc

        if not text:
            raise ChatError("Model boş yanıt döndürdü.")
        return Reply(
            text=text,
            latency_ms=round((time.perf_counter() - started) * 1000),
            usage=data.get("usage") or {},
            model=data.get("model"),
            finish_reason=choice.get("finish_reason"),
            request_id=data.get("id"),
        )


def add_model_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--provider", choices=ENDPOINTS, default="ollama")
    parser.add_argument("--model", default=os.getenv("CHAT_MODEL"))
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--max-tokens", type=int, default=250)


def create_client(args: argparse.Namespace, parser: argparse.ArgumentParser) -> ChatClient:
    if not args.model:
        parser.error("--model veya CHAT_MODEL gereklidir.")
    if not math.isfinite(args.temperature) or not 0 <= args.temperature <= 2:
        parser.error("--temperature 0 ile 2 arasında olmalıdır.")
    if args.max_tokens <= 0:
        parser.error("--max-tokens pozitif olmalıdır.")
    try:
        return ChatClient(args)
    except ChatError as exc:
        parser.error(str(exc))


class ChatSession:
    def __init__(self, variant, complete=None):
        self.variant = variant
        self.complete = complete
        self.messages = [{"role": "system", "content": system_prompt(variant)}]
        self.policy = SupportPolicy()

    def reply(self, text: str) -> Reply:
        message = {"role": "user", "content": text}
        if self.variant != POLICY_GUIDED:
            reply = self.complete([*self.messages, message])
            self.messages.extend([message, {"role": "assistant", "content": reply.text}])
            return reply

        started = time.perf_counter()
        normalized_text = normalized(text)
        sensitive = bool(SENSITIVE.search(normalized_text))
        identifier = bool(IDENTIFIERS.search(normalized_text))
        topic = self.policy.match_topic(normalized_text)
        classified = None
        source = "policy"
        if topic is None and self.complete and not sensitive and not identifier:
            try:
                classified = self.complete([self.messages[0], message])
                label = classified.text.strip().lower()
                topic = label if label in TOPICS else None
                source = "policy+model" if topic else "policy-fallback"
            except ChatError:
                source = "policy-fallback"

        answer = self.policy.answer(normalized_text, topic or "other", sensitive)
        if identifier and topic is None:
            answer = (
                "Oyuncu kimliğini veya sipariş numaranı burada paylaşma. "
                "Gerekirse oyundaki Ayarlar → Destek bölümüne yaz."
            )
        latency_ms = round((time.perf_counter() - started) * 1000)
        if classified:
            return replace(classified, text=answer, latency_ms=latency_ms, source=source)
        return Reply(answer, latency_ms, {}, None, None, None, source)


def chat(client: ChatClient | None, variant: str) -> None:
    session = ChatSession(variant, client.complete if client else None)
    print("Yıldız Adaları destek demosu. Kurgusal bilgi kullanın. Çıkmak için /quit yazın.")
    while True:
        try:
            text = input("Oyuncu > ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if text == "/quit":
            return
        if not text:
            continue

        try:
            reply = session.reply(text)
        except ChatError as exc:
            print(f"Hata: {exc}", file=sys.stderr)
            continue

        print(f"Destek > {reply.text}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    add_model_args(parser)
    parser.add_argument("--variant", choices=CHAT_VARIANTS, default=POLICY_GUIDED)
    args = parser.parse_args()
    needs_model = args.variant != POLICY_GUIDED or args.model
    chat(create_client(args, parser) if needs_model else None, args.variant)


if __name__ == "__main__":
    main()
