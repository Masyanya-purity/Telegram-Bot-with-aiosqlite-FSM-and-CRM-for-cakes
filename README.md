# Telegram-Bot with aiosqlite, FSM and CRM for cakes

A commercial asynchronous Telegram bot for cake ordering automation, built with Python and aiogram 3.x. Includes an embedded CRM system for admins to track and manage order statuses.

## 🛠 Features
* **Asynchronous Architecture:** High performance powered by `aiogram` and `aiosqlite`.
* **Finite State Machine (FSM):** Structured multi-step order form for cake type, weight, and custom requests.
* **Embedded CRM for Admins:** Inline buttons for order status tracking (`New` -> `Cooking` -> `Ready`) with instant customer notifications.
* **Persistent Storage:** Safe local SQLite database management using `aiosqlite`.
* **Input Security:** Token and personal IDs are separated for repository protection.

## 📦 Tech Stack
* Python 3.10+
* aiogram 3.x (Async Telegram Bot Framework)
* aiosqlite (Async SQLite wrapper)
* 
