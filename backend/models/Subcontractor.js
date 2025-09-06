import mongoose from "mongoose";

const subcontractorSchema = new mongoose.Schema({
    name: {
        type: String,
        required: true,
        trim: true,
    },
    contactPerson: {
        type: String,
        trim: true,
    },
    phone: {
        type: String,
        required: true,
    },
    machine_types: {
        type: [String], // An array of strings, e.g., ["Sewing", "Embroidery"]
        required: true,
    },
    cost_per_unit: {
        type: Number,
        required: true,
    },
    distance_km: {
        type: Number,
        required: true,
    },
    notes: {
        type: String,
        trim: true,
    },
}, { timestamps: true }); // Adds createdAt and updatedAt timestamps

export default mongoose.model("Subcontractor", subcontractorSchema);
