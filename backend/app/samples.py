from __future__ import annotations

from app.schemas import SampleRequestItem


SAMPLES: list[SampleRequestItem] = [
    SampleRequestItem(
        id="saas-portal",
        title="SaaS Landing Page & Client Portal",
        tag="Web App · Ambiguous Scope",
        summary="Vague aesthetic terms ('modern, premium'), undefined 'simple admin panel', and 'ASAP' timeline.",
        request_text=(
            "Hi team, we need a modern, premium website for our B2B analytics startup before our investor demo ASAP. "
            "It should have a clean landing page with pricing, a blog, and a simple client portal where users can log in and view their reports. "
            "We also need a simple admin panel so our team can manage accounts. "
            "We already have our brand logo and color palette ready, and we want it deployed on Vercel. "
            "Please make it mobile-friendly and fast, and let's keep the initial version lightweight so we can launch quickly."
        ),
        follow_up_example=(
            "Quick update after talking to our co-founder: we also need Stripe subscription billing inside the client portal, "
            "role-based permissions for team admins vs viewers, and we need the investor demo live by next Friday. "
            "Also, forget the blog for now — we won't have articles ready."
        ),
    ),
    SampleRequestItem(
        id="bakery-ecommerce",
        title="Artisan Bakery E-Commerce Store",
        tag="E-Commerce · Missing Logistics",
        summary="Explicit product count and payment method, but missing delivery zones, copy ownership, and conflicting timelines.",
        request_text=(
            "Hello! I run a neighborhood artisan bakery and want an online store for around 25 seasonal items. "
            "Customers must be able to pay with UPI and credit cards, and pick up orders from our shop. "
            "I want the site to feel warm and high-end like big luxury bakeries, and I need it ready in 2 weeks. "
            "Also we want custom cake ordering with live scheduling, though we want to keep things super basic and affordable. "
            "We will send photos later once everything is built."
        ),
        follow_up_example=(
            "Hi again! Can we add same-day local courier delivery with live tracking and an automated WhatsApp order alert? "
            "Also, our photographer is ready early so we can send product photos tomorrow."
        ),
    ),
    SampleRequestItem(
        id="fitness-mvp",
        title="Mobile Fitness Coaching MVP",
        tag="Mobile / Web · Unclear Auth & Content",
        summary="Clear target audience, unclear 'smart recommendations', missing platform choice (iOS/Android vs web) and content responsibilities.",
        request_text=(
            "We are launching a fitness coaching program for busy professionals and need an app MVP. "
            "Coaches should be able to upload workout videos and message clients directly. "
            "Clients need daily check-ins, progress tracking, and smart workout recommendations. "
            "Launch target is Q2, and the app needs to integrate with our existing calendar tool. "
            "Keep the UX intuitive and seamless."
        ),
        follow_up_example=(
            "Adding one more note: clients should also sync steps from Apple Health and Google Fit, "
            "and we want automated weekly PDF progress reports emailed every Sunday."
        ),
    ),
]


def get_sample_by_id(sample_id: str) -> SampleRequestItem | None:
    for sample in SAMPLES:
        if sample.id == sample_id:
            return sample
    return None
