# Defines the normal ranges and alert thresholds for different patient profiles.

PATIENT_PROFILES = {
    "P_1001": {
        "profile_name": "Post-op Adult",
        "bed_id": "BED_01",
        "hr_baseline": (65, 85),
        "spo2_baseline": (96, 99),
        "hr_threshold": 100,
        "spo2_threshold": 95
    },
    "P_1002": {
        "profile_name": "Pediatric",
        "bed_id": "BED_02",
        "hr_baseline": (75, 110),
        "spo2_baseline": (95, 99),
        "hr_threshold": 120,
        "spo2_threshold": 95
    },
    "P_1003": {
        "profile_name": "Elderly (COPD)",
        "bed_id": "BED_03",
        "hr_baseline": (60, 80),
        "spo2_baseline": (93, 97),
        "hr_threshold": 90,
        "spo2_threshold": 92
    }
}
