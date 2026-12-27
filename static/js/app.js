
"use strict";

const $ = id => document.getElementById(id);

let token = null;
let conversationId = null;
let profile = null;
let latestOrderId = null;
let constraints = {};
let cart = null;
let busy = false;
let pendingApproval = false;
let pendingExtra = false;

const money = value =>
    `₹${Number(value || 0).toFixed(2)}`;

async function api(path, method = "GET", body) {
    const headers = {};

    if (token) {
        headers.Authorization = `Bearer ${token}`;
    }

    if (body !== undefined) {
        headers["Content-Type"] = "application/json";
    }

    const response = await fetch(path, {
        method,
        headers,
        body: body === undefined
            ? undefined
            : JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : JSON.stringify(data.detail || data)
        );
    }

    return data;
}

function selectedProfile() {
    return {
        city: $("city").value,
        diet: $("diet").value,
        budget: Number($("budget").value),
        allergens: Array.from(
            document.querySelectorAll(
                ".allergen-grid input:checked"
            )
        ).map(input => input.value)
    };
}

async function startSession(data) {
    token = data.access_token || data.token;

    if (!token) {
        throw new Error("Authentication token missing");
    }

    profile = await api("/api/auth/me");

    $("authScreen").classList.add("hidden");
    $("workspace").classList.remove("hidden");
    $("logoutBtn").classList.remove("hidden");

    renderProfile();
    await refreshCart();
}

function renderProfile() {
    const lines = [
        `City: ${profile.city}`,
        `Diet: ${profile.diet}`,
        `Budget: ${money(profile.budget)}`,
        `Avoid: ${(profile.allergens || []).join(", ") || "None listed"}`
    ];

    $("profileInfo").replaceChildren();

    for (const line of lines) {
        const div = document.createElement("div");
        div.textContent = line;
        $("profileInfo").append(div);
    }
}

$("demoForm").addEventListener("submit", async event => {
    event.preventDefault();

    const button = event.target.querySelector(
        "button[type=submit]"
    );

    button.disabled = true;
    $("authError").textContent = "";

    try {
        const data = await api(
            "/api/eval/token",
            "POST",
            selectedProfile()
        );

        await startSession(data);

    } catch (error) {
        $("authError").textContent = error.message;
    } finally {
        button.disabled = false;
    }
});

$("accountForm").addEventListener("submit", async event => {
    event.preventDefault();

    const button = event.target.querySelector(
        "button[type=submit]"
    );

    button.disabled = true;

    try {
        const mode = $("accountMode").value;

        const body = {
            email: $("email").value,
            password: $("password").value
        };

        if (mode === "signup") {
            Object.assign(body, selectedProfile(), {
                name: $("accountName").value,
                address: $("address").value
            });
        }

        const data = await api(
            `/api/auth/${mode}`,
            "POST",
            body
        );

        await startSession(data);

    } catch (error) {
        $("authError").textContent = error.message;
    } finally {
        button.disabled = false;
    }
});

$("logoutBtn").addEventListener("click", () => {
    if (!busy) location.reload();
});

function scrollChat() {
    $("messages").scrollTop =
        $("messages").scrollHeight;
}

function addMessage(role, text) {
    $("welcome")?.classList.add("hidden");

    const wrapper = document.createElement("div");
    wrapper.className = `message ${role}`;

    const label = document.createElement("div");
    label.className = "message-label";
    label.textContent = role === "user"
        ? "YOU"
        : "✦ GENIE";

    const body = document.createElement("div");
    body.className = "message-body";
    body.textContent = text;

    wrapper.append(label, body);
    $("messages").append(wrapper);

    scrollChat();

    return body;
}

function toolEvent(text, failed = false) {
    $("activity").classList.remove("hidden");

    const div = document.createElement("div");

    div.className = failed
        ? "tool-event failed"
        : "tool-event";

    div.textContent = text;

    $("activity").append(div);

    $("activity").scrollTop =
        $("activity").scrollHeight;
}

function setBusy(value) {
    busy = value;

    $("sendBtn").disabled = value;
    $("messageInput").disabled = value;
    $("newChatBtn").disabled = value;
    $("logoutBtn").disabled = value;

    updateButtons();
}

function updateButtons() {
    $("checkoutBtn").disabled =
        busy || !cart?.items?.length;

    $("confirmBtn").disabled = busy;
    $("extraConfirmBtn").disabled = busy;
    $("trackBtn").disabled = busy;
    $("cancelBtn").disabled = busy;

    $("confirmBtn").classList.toggle(
        "hidden",
        !pendingApproval
    );

    $("extraConfirmBtn").classList.toggle(
        "hidden",
        !pendingExtra
    );

    document.querySelectorAll(
        ".quantity-controls button"
    ).forEach(button => {
        button.disabled = busy;
    });
}

async function refreshCart() {
    cart = await api("/api/cart");
    renderCart();
}

function renderCart() {
    $("cartItems").replaceChildren();

    const items = cart.items || [];

    $("cartCount").textContent = cart.item_count || 0;

    if (!items.length) {
        const empty = document.createElement("div");
        empty.className = "empty-cart";
        empty.textContent = "Your cart is empty. Ask Genie to find something delicious.";
        $("cartItems").append(empty);
    }

    for (const item of items) {
        const card = document.createElement("div");
        card.className = "cart-item";

        const name = document.createElement("strong");
        name.textContent = item.name;

        const restaurant = document.createElement("small");
        restaurant.textContent = item.restaurant_name;

        const bottom = document.createElement("div");
        bottom.className = "item-bottom";

        const controls = document.createElement("div");
        controls.className = "quantity-controls";

        const minus = document.createElement("button");
        minus.textContent = "−";
        minus.setAttribute("aria-label", "Decrease quantity");

        minus.onclick = () => sendMessage(
            item.quantity === 1
                ? `Remove dish ${item.dish_id} from my cart.`
                : `Set quantity of dish ${item.dish_id} to ${item.quantity - 1}.`
        );

        const quantity = document.createElement("span");
        quantity.textContent = item.quantity;

        const plus = document.createElement("button");
        plus.textContent = "+";
        plus.setAttribute("aria-label", "Increase quantity");

        plus.onclick = () => sendMessage(
            `Set quantity of dish ${item.dish_id} to ${item.quantity + 1}.`
        );

        controls.append(minus, quantity, plus);

        const price = document.createElement("strong");
        price.textContent = money(item.line_total);

        bottom.append(controls, price);
        card.append(name, restaurant, bottom);

        $("cartItems").append(card);
    }

    $("subtotal").textContent = money(cart.subtotal);
    $("deliveryFee").textContent = money(cart.delivery_fee);
    $("cartTotal").textContent = money(cart.total);

    const budget = Math.min(
        Number(profile.budget),
        Number(constraints.max_price ?? profile.budget)
    );

    const percentage = budget > 0
        ? Math.min(100, cart.total / budget * 100)
        : 0;

    $("budgetFill").style.width = `${percentage}%`;

    $("budgetFill").style.background =
        cart.total > budget ? "#b91c1c" : "#15803d";

    $("budgetText").textContent =
        `${money(cart.total)} of ${money(budget)} budget`;

    updateButtons();
}

function processResult(result) {
    conversationId = result.conversation_id;
    constraints = result.constraints || {};

    pendingApproval = false;
    pendingExtra = false;

    for (const call of result.tool_calls || []) {

        const output = call.result?.result || call.result;

        if (!output || output.error) continue;

        if (call.name === "preview_order") {
            pendingApproval = Boolean(
                output.confirmation_id
            );
        }

        if (call.name === "place_order") {
            latestOrderId = output.order_id;

            showOrder(output);
        }
    }

    if (
        result.metrics?.model === "deterministic-controller"
        && result.reply.includes(
            "'Confirm high value order'"
        )
        && !(result.tool_calls || []).length
    ) {
        pendingExtra = true;
    }

    updateButtons();
}

async function sendMessage(message) {
    message = message.trim();

    if (!message || busy || !token) return;

    setBusy(true);

    $("messageInput").value = "";
    $("activity").replaceChildren();
    $("activity").classList.add("hidden");

    addMessage("user", message);

    const reply = addMessage(
        "assistant",
        "Genie is thinking..."
    );

    let receivedText = false;
    let completed = false;

    try {
        const response = await fetch("/api/chat/stream", {
            method: "POST",
            headers: {
                "Authorization": `Bearer ${token}`,
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                message,
                conversation_id: conversationId
            })
        });

        if (!response.ok || !response.body) {
            throw new Error(
                `Chat request failed (${response.status})`
            );
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();

        let buffer = "";

        while (true) {
            const { value, done } = await reader.read();

            buffer += decoder.decode(value, {
                stream: !done
            });

            let boundary;

            while (
                (boundary = buffer.indexOf("\n\n")) !== -1
            ) {
                const frame = buffer.slice(0, boundary);
                buffer = buffer.slice(boundary + 2);

                if (!frame.startsWith("data: ")) {
                    continue;
                }

                const event = JSON.parse(frame.slice(6));
                const data = event.data;

                switch (event.type) {

                    case "text_delta":
                        if (!receivedText) {
                            reply.textContent = "";
                            receivedText = true;
                        }

                        reply.textContent += data.delta;
                        scrollChat();
                        break;

                    case "tool_start":
                        toolEvent(`↻ MCP · ${data.name}`);
                        break;

                    case "tool_end":
                        toolEvent(
                            `${data.success ? "✓" : "!"} MCP · ${data.name}`,
                            !data.success
                        );

                        await refreshCart().catch(() => {});
                        break;

                    case "done":
                        reply.textContent = data.reply;
                        processResult(data);
                        completed = true;
                        scrollChat();
                        break;

                    case "error":
                        throw new Error(data.message);
                }
            }

            if (done) break;
        }

        if (!completed) {
            throw new Error("Streaming connection interrupted.");
        }

    } catch (error) {
        pendingApproval = false;
        pendingExtra = false;

        reply.textContent =
            `${error.message}\nCheck your cart or order status before retrying.`;

    } finally {
        await refreshCart().catch(error => {
            toolEvent(
                `Cart refresh failed: ${error.message}`,
                true
            );
        });

        setBusy(false);
        $("messageInput").focus();
        scrollChat();
    }
}

$("chatForm").addEventListener("submit", event => {
    event.preventDefault();
    sendMessage($("messageInput").value);
});

$("messageInput").addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage($("messageInput").value);
    }
});

document.querySelectorAll("[data-prompt]").forEach(button => {
    button.addEventListener("click", () => {
        if (
            button.dataset.prompt === "Track my latest order"
            && latestOrderId
        ) {
            refreshOrder();
        } else {
            sendMessage(button.dataset.prompt);
        }
    });
});

$("checkoutBtn").onclick = () => sendMessage("Checkout");

$("confirmBtn").onclick = () => {
    sendMessage("Yes, confirm");
};

$("extraConfirmBtn").onclick = () => {
    sendMessage("Confirm high value order");
};

$("newChatBtn").onclick = () => {
    if (busy) return;

    // Preserve the conversation while items remain
    // so active safety restrictions are not lost.

    if (cart?.items?.length) {
        addMessage(
            "assistant",
            "Please finish checkout or remove the items in your cart before starting a new conversation."
        );
        return;
    }

    conversationId = null;
    constraints = {};
    pendingApproval = false;
    pendingExtra = false;

    document.querySelectorAll(".message").forEach(
        element => element.remove()
    );

    $("welcome")?.classList.remove("hidden");
    $("activity").classList.add("hidden");

    renderCart();
};

function showOrder(order) {
    $("orderPanel").classList.remove("hidden");

    $("orderStatus").textContent =
        `${order.status.replaceAll("_", " ")} · ${money(order.total)}`;

    $("orderId").textContent = order.order_id;

    $("cancelBtn").classList.toggle(
        "hidden",
        !order.can_cancel
    );
}

async function refreshOrder() {
    if (!latestOrderId || busy) return;

    try {
        const order = await api(
            `/api/orders/${latestOrderId}`
        );

        showOrder(order);

    } catch (error) {
        addMessage("assistant", error.message);
    }
}

$("trackBtn").onclick = refreshOrder;

$("cancelBtn").onclick = async () => {
    if (!latestOrderId || busy) return;

    if (!window.confirm(
        "Cancel this simulated order?"
    )) return;

    setBusy(true);

    try {
        const order = await api(
            `/api/orders/${latestOrderId}/cancel`,
            "POST"
        );

        showOrder(order);

        addMessage(
            "assistant",
            `Order status: ${order.status}`
        );

    } catch (error) {
        addMessage("assistant", error.message);
    } finally {
        setBusy(false);
    }
};
