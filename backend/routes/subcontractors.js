import express from "express";
import Subcontractor from "../models/Subcontractor.js";

const router = express.Router();

// GET all subcontractors
router.get("/", async (req, res) => {
    try {
        const subcontractors = await Subcontractor.find();
        res.json(subcontractors);
    } catch (err) {
        res.status(500).json({ message: err.message });
    }
});

// POST (create) a new subcontractor
router.post("/", async (req, res) => {
    const subcontractor = new Subcontractor({
        name: req.body.name,
        contactPerson: req.body.contactPerson,
        phone: req.body.phone,
        machine_types: req.body.machine_types,
        cost_per_unit: req.body.cost_per_unit,
        distance_km: req.body.distance_km,
        notes: req.body.notes,
    });

    try {
        const newSubcontractor = await subcontractor.save();
        res.status(201).json(newSubcontractor);
    } catch (err) {
        res.status(400).json({ message: err.message });
    }
});

// PUT (update) a subcontractor
router.put("/:id", async (req, res) => {
    try {
        const updatedSubcontractor = await Subcontractor.findByIdAndUpdate(
            req.params.id,
            req.body,
            { new: true } // This option returns the updated document
        );
        if (!updatedSubcontractor) return res.status(404).json({ message: "Subcontractor not found" });
        res.json(updatedSubcontractor);
    } catch (err) {
        res.status(400).json({ message: err.message });
    }
});

// DELETE a subcontractor
router.delete("/:id", async (req, res) => {
    try {
        const subcontractor = await Subcontractor.findByIdAndDelete(req.params.id);
        if (!subcontractor) return res.status(404).json({ message: "Subcontractor not found" });
        res.json({ message: "Deleted Subcontractor" });
    } catch (err) {
        res.status(500).json({ message: err.message });
    }
});


export default router;
