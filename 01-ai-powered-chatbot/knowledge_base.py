"""FAQ knowledge base and contextual follow-up rules for customer support."""

from __future__ import annotations

FAQ_INTENTS: list[dict[str, object]] = [
    {
        "tag": "greeting",
        "patterns": [
            "hi",
            "hello",
            "hey",
            "good morning",
            "good afternoon",
            "good evening",
            "is anyone there",
            "start chat",
        ],
        "responses": [
            (
                "Hello! Welcome to TechNova Support. I can help you with order tracking, "
                "shipping times, returns, refunds, billing, account access, and product warranty. "
                "How can I help you today?"
            )
        ],
        "follow_up_hint": "Try asking: 'Where is my order?' or 'What is your return policy?'",
    },
    {
        "tag": "order_tracking",
        "patterns": [
            "where is my order",
            "track my order",
            "order status",
            "check delivery status",
            "tracking number",
            "when will my package arrive",
            "my package has not arrived",
        ],
        "responses": [
            (
                "You can track your order anytime from Account -> My Orders using your "
                "order ID (for example, #TN-4092). Once shipped, a live courier tracking link "
                "is also sent to your registered email address."
            )
        ],
        "follow_up_hint": "Ask 'how long does shipping take' or 'my tracking is stuck' for more help.",
    },
    {
        "tag": "shipping_info",
        "patterns": [
            "how long does shipping take",
            "shipping time",
            "delivery options",
            "express delivery",
            "international shipping",
            "shipping charges",
            "free shipping",
        ],
        "responses": [
            (
                "Standard shipping takes 3-5 business days (free on orders above $50). "
                "Express delivery arrives in 1-2 business days for $9.99, and international "
                "orders typically take 7-12 business days."
            )
        ],
        "follow_up_hint": "Need to change your delivery address or track an active shipment?",
    },
    {
        "tag": "returns_policy",
        "patterns": [
            "return policy",
            "how do i return an item",
            "can i return my product",
            "exchange item",
            "send product back",
            "return window",
            "damaged item received",
        ],
        "responses": [
            (
                "We offer a 30-day hassle-free return policy on unused items in original packaging. "
                "Go to Account -> My Orders -> Request Return to generate a prepaid return label. "
                "If your item arrived damaged, replacement shipping is completely free."
            )
        ],
        "follow_up_hint": "You can follow up with 'how long does a refund take?'",
    },
    {
        "tag": "refund_status",
        "patterns": [
            "when will i get my refund",
            "refund status",
            "how long does a refund take",
            "money back",
            "refund not received",
            "cancel order and get refund",
        ],
        "responses": [
            (
                "Refunds are processed within 2 business days after we inspect your returned item, "
                "and funds usually appear in your bank or card statement within 3-5 business days."
            )
        ],
        "follow_up_hint": "If it has been over 7 business days, ask to speak with a human agent.",
    },
    {
        "tag": "payment_billing",
        "patterns": [
            "payment methods",
            "credit card failed",
            "billing issue",
            "double charged",
            "download invoice",
            "upi or paypal",
            "promo code not working",
        ],
        "responses": [
            (
                "We accept Visa, Mastercard, American Express, PayPal, UPI, and net banking. "
                "You can download GST/tax invoices from Account -> Billing History. If a payment "
                "failed but your account was debited, the hold automatically reverses in 24-48 hours."
            )
        ],
        "follow_up_hint": "Ask about 'refund status' if a duplicate charge has not reversed after 48 hours.",
    },
    {
        "tag": "account_password",
        "patterns": [
            "forgot password",
            "reset password",
            "cannot login",
            "locked out of account",
            "change email address",
            "two factor authentication",
            "update profile",
        ],
        "responses": [
            (
                "To reset your password, click 'Forgot Password' on the login page and follow the "
                "verification link sent to your email. For 2FA or email updates, visit "
                "Account -> Security Settings."
            )
        ],
        "follow_up_hint": "Still locked out? Ask to connect with a support specialist.",
    },
    {
        "tag": "warranty_support",
        "patterns": [
            "product warranty",
            "warranty claim",
            "device stopped working",
            "technical support",
            "hardware issue",
            "repair service",
            "guarantee period",
        ],
        "responses": [
            (
                "All TechNova hardware includes a 1-year standard manufacturer warranty covering "
                "defects and malfunctions. To file a claim, keep your serial number and invoice "
                "handy and submit a ticket under Support -> Warranty Claim."
            )
        ],
        "follow_up_hint": "Ask 'how long does a repair or replacement take?' for timeline details.",
    },
    {
        "tag": "human_agent",
        "patterns": [
            "talk to a human",
            "speak to agent",
            "customer care number",
            "live support",
            "connect me to representative",
            "contact support team",
            "support hours",
        ],
        "responses": [
            (
                "Our human support specialists are available Monday-Saturday, 9:00 AM to 8:00 PM. "
                "You can reach them at support@technova.example or call +1-800-555-0199 with your "
                "session ID for priority assistance."
            )
        ],
        "follow_up_hint": None,
    },
    {
        "tag": "thanks",
        "patterns": [
            "thanks",
            "thank you",
            "appreciate your help",
            "that helped",
            "great support",
            "awesome thanks",
        ],
        "responses": [
            "You're very welcome! Let me know if there is anything else I can assist you with."
        ],
        "follow_up_hint": None,
    },
    {
        "tag": "goodbye",
        "patterns": [
            "bye",
            "goodbye",
            "see you later",
            "exit",
            "close chat",
            "have a nice day",
        ],
        "responses": [
            "Goodbye! Thank you for contacting TechNova Support. Have a wonderful day!"
        ],
        "follow_up_hint": None,
    },
]

# Contextual follow-up rules triggered when a user sends a short/ambiguous follow-up
# like "how long does it take?" or "what if it is damaged?" right after a related topic.
CONTEXTUAL_FOLLOWUPS: dict[str, list[dict[str, object]]] = {
    "order_tracking": [
        {
            "keywords": ("stuck", "delayed", "late", "not moving", "days", "long"),
            "response": (
                "If your tracking hasn't updated for more than 48 hours, the carrier may be "
                "experiencing a transit scan delay. Please share your order ID with "
                "support@technova.example and we will open a carrier trace right away."
            ),
            "intent": "order_tracking_followup",
        }
    ],
    "returns_policy": [
        {
            "keywords": ("how long", "days", "time", "refund", "money"),
            "response": (
                "Once your return package reaches our warehouse, inspection takes up to "
                "2 business days and your refund is credited within 3-5 business days."
            ),
            "intent": "refund_status",
        },
        {
            "keywords": ("damaged", "broken", "wrong", "defective"),
            "response": (
                "For damaged or wrong items, upload a quick photo under Account -> My Orders -> "
                "Report Issue and we will ship a free replacement immediately—no return fee."
            ),
            "intent": "returns_damaged_followup",
        },
    ],
    "warranty_support": [
        {
            "keywords": ("how long", "days", "time", "take", "replace"),
            "response": (
                "Approved warranty claims are typically resolved within 5-7 business days, "
                "either via repair or a direct unit replacement."
            ),
            "intent": "warranty_followup",
        }
    ],
    "shipping_info": [
        {
            "keywords": ("cost", "price", "fee", "free", "charge", "much"),
            "response": (
                "Standard shipping is completely free on orders over $50 (otherwise $4.99). "
                "Express 1-2 day shipping is $9.99."
            ),
            "intent": "shipping_cost_followup",
        }
    ],
}

SUPPORT_KNOWLEDGE_DOCUMENT = "\n".join(
    f"{item['tag']}: {' '.join(item['responses'])}" for item in FAQ_INTENTS
)
