import mongoose from "mongoose";

// This is a schema for the subcontractor object that will be embedded within an order
const embeddedSubcontractorSchema = new mongoose.Schema({
    name: String,
    contactPerson: String,
    phone: String,
    machine_types: [String],
    cost_per_unit: Number,
    distance_km: Number,
    notes: String
}, { _id: false }); // _id: false prevents creating a separate ID for the embedded object

const orderSchema = new mongoose.Schema({
    customerName: String,
    company: String,
    expectedDelivery: Date,
    industry: String,
    design: String,
    color: String,
    material: String,
    buttons: String,
    sizes: {
        S: { type: Number, default: 0 },
        M: { type: Number, default: 0 },
        L: { type: Number, default: 0 },
        XL: { type: Number, default: 0 }
    },
    routingDecision: { type: String, default: "Pending" },
    fabricRecommendation: { type: String, default: "Pending" },
    fabricReason: { type: String, default: "Pending" },

    // ✅ NEW: Add the subcontractor field to store the assigned subcontractor's details
    subcontractor: {
        type: embeddedSubcontractorSchema,
        required: false // It's not required because an order might be in-house
    },

    productionStages: {
        cutting: { type: String, default: "Pending" },
        sewing: { type: String, default: "Pending" },
        embroidery: { type: String, default: "Pending" },
        ironing: { type: String, default: "Pending" },
        packing: { type: String, default: "Pending" },
        delivered: { type: String, default: "Pending" }
    },
    status: { type: String, default: "Pending" }
}, { timestamps: true });

export default mongoose.model("Order", orderSchema);
