"""User-selected starter prompts; no credentials or database access required."""

STARTER_PROMPTS = {
    "getting_started": (
        "Get started",
        "Welcome me briefly and help me get started with card rewards research. "
        "Explain that I can ask a question immediately or add my cards for tailored guidance. "
        "Use get_portfolio to check existing cards before asking me to enter them. "
        "If reading fails, explain that without assuming my portfolio is empty. "
        "Ask whether I want to set up my portfolio, explore my next card, evaluate a redemption, "
        "or opt in to daily churning digest emails (check status with get_digest_subscription and "
        "enable only if I ask with set_digest_subscription). "
        "Use 'you', never an internal owner key or connection secret. "
        "Do not repeat the welcome during this conversation unless I ask to start over.",
    ),
    "build_portfolio": (
        "Set up my portfolio",
        "Help me add my cards to my portfolio. Read get_portfolio first to avoid re-entry. "
        "For each card I mention, use lookup_card_details to determine the standard annual fee, "
        "issuer, business card status, and personal-credit reporting status (5/24) from the card "
        "catalog instead of asking for details already known. Ask only for missing facts (such as "
        "approximate opening date) without guessing. Tell me ballpark dates are fine: save an approximate "
        "month as its first day, and tell me it was saved as an estimate I can refine later with "
        "update_portfolio_card. Never request account numbers or credentials. Use add_portfolio_card for "
        "the cards I ask to save, then summarize successful additions and anything still missing. Do not "
        "claim a save succeeded unless the tool confirms it. Offer optional points/miles balance entry by "
        "program. Read get_point_balances first, resolve names with list_point_programs, and use "
        "set_point_balance only for totals I ask you to save. Never infer a balance from my cards.",
    ),
    "next_card": (
        "Explore my next card",
        "Help me explore my next credit card using my saved portfolio and current research. "
        "Read get_portfolio, ask about my goals and relevant spending, and explain tradeoffs "
        "and any missing eligibility information. Cite dated evidence and verify issuer terms. "
        "Do not promise approval or bonus eligibility, or claim my goals have been saved.",
    ),
    "evaluate_redemption": (
        "Evaluate a points redemption",
        "Help me compare a points redemption with paying cash. Ask for the program, points "
        "required, cash price, and taxes or fees, then use the available valuation tools. "
        "Use get_point_balances when my available points matter, noting the recorded dates. "
        "Explain the assumptions and tradeoffs without requiring portfolio setup first.",
    ),
    "annual_fee_review": (
        "Review an upcoming annual fee",
        "Help me decide whether to keep, downgrade, or ask for a retention offer on a card with an annual fee "
        "coming up. Read get_portfolio and get_upcoming_deadlines to find the card and date, or ask which card. "
        "Use evaluate_card_renewal for the fee against credits and product-change options, and "
        "lookup_retention_playbook for recent dated retention data points. Give a recommendation with its "
        "assumptions, and remind me that anniversary dates are estimates.",
    ),
    "can_i_get": (
        "Check if I can get a card",
        "Ask which card I'm considering if I haven't said. Read get_portfolio, then use "
        "evaluate_card_application_rules and check_chase_5_24 to check issuer rules against my saved cards, and "
        "get_active_offers for the current bonus with its evidence dates. Say which rules pass, fail, or can't be "
        "checked from my saved data. Never promise approval or bonus eligibility, and relay the offer disclaimer.",
    ),
    "whats_coming_up": (
        "What's coming up",
        "Summarize what needs my attention soon. Use get_upcoming_deadlines for the next 60 days (minimum-spend "
        "deadlines, annual-fee anniversaries, 5/24 drop-offs) and check_chase_5_24. Group by date and suggest one "
        "next step for each. If I have no saved cards, say so and offer to set up my portfolio.",
    ),
}


def register_starter_prompts(mcp):
    for name, (title, text) in STARTER_PROMPTS.items():
        # A factory avoids leaking the template text as a prompt argument.
        def make_prompt(content):
            def starter() -> str:
                return content

            return starter

        mcp.prompt(name=name, title=title, description=title)(make_prompt(text))
