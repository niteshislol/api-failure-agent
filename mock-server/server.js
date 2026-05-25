const express = require('express');
const cors = require('cors');

const app = express();
const port = 3000;

app.use(cors());

// Global states for manual failure injection
let forceUsersError = false;
let forcePaymentsSpike = false;
let forceOrdersTimeout = false;

// Middleware to log all requests
app.use((req, res, next) => {
    const start = Date.now();
    res.on('finish', () => {
        const ms = Date.now() - start;
        console.log(`[${new Date().toISOString()}] ${req.method} ${req.path} ${res.statusCode} ${ms}ms`);
    });
    next();
});

// --- INJECTION ENDPOINTS ---
app.post('/inject/users', (req, res) => { forceUsersError = true; res.json({ status: "injected" }); });
app.post('/inject/payments', (req, res) => { forcePaymentsSpike = true; res.json({ status: "injected" }); });
app.post('/inject/orders', (req, res) => { forceOrdersTimeout = true; res.json({ status: "injected" }); });
app.post('/restart', (req, res) => { 
    forceUsersError = false; 
    forcePaymentsSpike = false; 
    forceOrdersTimeout = false; 
    res.json({ status: "restarted" }); 
});

// GET /health -> always returns { status: "ok", uptime: <seconds> }
app.get('/health', (req, res) => {
    res.json({ status: "ok", uptime: process.uptime() });
});

// GET /users
app.get('/users', (req, res) => {
    if (forceUsersError) {
        res.status(500).json({ error: "Database connection failed" });
    } else {
        res.json({ users: ["alice", "bob", "charlie"] });
    }
});

// GET /payments
app.get('/payments', (req, res) => {
    let delay = forcePaymentsSpike ? Math.floor(Math.random() * (5000 - 3000 + 1)) + 3000 : Math.floor(Math.random() * (200 - 50 + 1)) + 50;
    
    setTimeout(() => {
        res.json({ payment: "processed", latency_ms: delay });
    }, delay);
});

// GET /orders
app.get('/orders', (req, res) => {
    if (forceOrdersTimeout) {
        setTimeout(() => {
            res.json({ orders: [1, 2, 3] });
        }, 8000);
    } else {
        res.json({ orders: [1, 2, 3] });
    }
});

app.listen(port, () => {
    console.log(`Mock server running on http://localhost:${port}`);
});
