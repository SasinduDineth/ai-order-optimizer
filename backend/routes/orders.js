import express from "express";
import axios from "axios"; // ✅ Import axios
import Order from "../models/Order.js";

const router = express.Router();

// The Python AI service URL
const AI_API_URL = "http://localhost:5001";

// Create a new order by calling the AI service for predictions
router.post("/", async (req, res) => {
    try {
        const {
            industry,
            design,
            order_quantity,
            urgency,
            staff_availability,
            machine_availability,
            required_machine_type, // Make sure this is sent from the frontend
        } = req.body;

        
        
        // Call for fabric recommendation
        const fabricResponse = await axios.post(`${AI_API_URL}/predict-fabric`, {
            industry,
            design,
        });

        // Call for routing decision
        const routingResponse = await axios.post(`${AI_API_URL}/predict-routing`, {
            urgency,
            staff_availability,
            machine_availability,
            required_machine_type,
        });

        // Extract the predictions from the API responses
        const { fabricRecommendation, fabricReason } = fabricResponse.data;
        const { routingDecision } = routingResponse.data;

        
        const orderData = {
            ...req.body,
            fabricRecommendation, // From AI
            fabricReason,         // From AI
            routingDecision,      // From AI
        };

        const order = new Order(orderData);
        await order.save();
        res.status(201).json(order); // Send 201 status for created
    } catch (err) {
        // Log the detailed error
        console.error("Error creating order or calling AI service:", err.message);
        res.status(500).json({ error: "Failed to create order. Check service logs." });
    }
});


// Get all orders
router.get("/", async (req, res) => {
    try {
        const orders = await Order.find();
        res.json(orders);
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// Update order (status, fabricRecommendation, routingDecision, etc.)
router.put("/:id", async (req, res) => {
    try {
        const order = await Order.findByIdAndUpdate(req.params.id, req.body, { new: true });
        if (!order) return res.status(404).json({ error: "Order not found" });
        res.json(order);
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// Update a specific production stage
router.put("/:id/stage", async (req, res) => {
    try {
        const { stage, value } = req.body;
        const validStages = ["cutting", "sewing", "embroidery", "ironing", "packing", "delivered"];
        if (!validStages.includes(stage)) {
            return res.status(400).json({ error: "❌ Invalid production stage" });
        }

        const update = {};
        update[`productionStages.${stage}`] = value;

        const order = await Order.findByIdAndUpdate(req.params.id, { $set: update }, { new: true });
        if (!order) return res.status(404).json({ error: "Order not found" });

        res.json(order);
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

// Delete order
router.delete("/:id", async (req, res) => {
    try {
        const order = await Order.findByIdAndDelete(req.params.id);
        if (!order) return res.status(404).json({ error: "Order not found" });
        res.json({ message: "✅ Order deleted successfully" });
    } catch (err) {
        res.status(500).json({ error: err.message });
    }
});

export default router;