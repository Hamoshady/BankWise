# FA-04 conversational architecture

The existing authenticated chat route dispatches a typed advisory request within AssistantWorkflow before any writable banking graph is constructed. The LangGraph read branch calls the same FA-03 service as the dashboard endpoint. Its output projection selects the requested section and retains the exact values and evidence. The existing planner and banking confirmation graph retain their previous tools and persistence behavior.

The advisory branch handles English and Arabic intents with deterministic patterns. ISO date pairs use Cairo inclusive-start/exclusive-end semantics. Relative months resolve against the Cairo calendar. An unresolved period or account scope produces a clarification rather than an attributed number. A comparison without equivalent complete verified months abstains. Advisory output uses localized static copy and FA-03 recommendation text.
