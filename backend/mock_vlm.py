"""
Mock VLM Analyzer - Simulates ai_module.py get_wildlife_info behavior
Generates template-based wildlife information without actual VLM API calls
"""

import random
from typing import Dict, Optional


class MockVLM:
    """Mock VLM analyzer that generates wildlife information from templates"""
    
    # Wildlife information templates matching ai_module.py Wildlife model
    WILDLIFE_TEMPLATES = {
        "bird": {
            "is_animal": True,
            "common_name": "Common Bird",
            "scientific_name": "Aves sp.",
            "description": "A bird with feathers, wings, and the ability to fly.",
            "habitat": "Found in various habitats including forests, grasslands, and urban areas.",
            "behavior": "Typically feeds on seeds, insects, or small prey. May be migratory.",
            "safety_info": "Generally harmless to humans. Observe from a distance.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "cat": {
            "is_animal": True,
            "common_name": "Domestic Cat",
            "scientific_name": "Felis catus",
            "description": "A small carnivorous mammal, often kept as a pet.",
            "habitat": "Domesticated, found in human habitations worldwide.",
            "behavior": "Solitary hunter, active during dawn and dusk. Territorial.",
            "safety_info": "Generally safe but may scratch or bite if threatened.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "dog": {
            "is_animal": True,
            "common_name": "Domestic Dog",
            "scientific_name": "Canis familiaris",
            "description": "A domesticated carnivore of the family Canidae.",
            "habitat": "Domesticated, found worldwide in human care.",
            "behavior": "Social pack animal, loyal to owners, varies greatly by breed.",
            "safety_info": "Approach with caution if unfamiliar. Most are friendly.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "deer": {
            "is_animal": True,
            "common_name": "White-tailed Deer",
            "scientific_name": "Odocoileus virginianus",
            "description": "A medium-sized deer native to the Americas, recognized by its white tail.",
            "habitat": "Forests, grasslands, and suburban areas across North America.",
            "behavior": "Herbivorous, active during dawn and dusk, may travel in small groups.",
            "safety_info": "Generally non-aggressive but may defend themselves if cornered. Keep distance during mating season.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "bear": {
            "is_animal": True,
            "common_name": "Black Bear",
            "scientific_name": "Ursus americanus",
            "description": "A medium-sized bear found in North American forests.",
            "habitat": "Forests, mountains, and areas with dense vegetation.",
            "behavior": "Omnivorous, typically shy of humans but can be dangerous if surprised or protecting cubs.",
            "safety_info": "DANGER: Keep at least 100 meters distance. Make noise while hiking. Never approach cubs. Back away slowly if encountered.",
            "conservation_status": "LC",
            "is_dangerous": True
        },
        "elephant": {
            "is_animal": True,
            "common_name": "African Elephant",
            "scientific_name": "Loxodonta africana",
            "description": "The largest land animal, known for its trunk and large ears.",
            "habitat": "Savannas, forests, and grasslands of Africa.",
            "behavior": "Highly intelligent, social animals living in matriarchal herds.",
            "safety_info": "DANGER: Extremely dangerous when threatened. Keep safe distance of at least 50 meters. Never come between mother and calf.",
            "conservation_status": "EN",
            "is_dangerous": True
        },
        "wolf": {
            "is_animal": True,
            "common_name": "Gray Wolf",
            "scientific_name": "Canis lupus",
            "description": "A large canine native to wilderness areas.",
            "habitat": "Forests, tundra, and grasslands of the Northern Hemisphere.",
            "behavior": "Pack hunter, primarily active at night, highly territorial.",
            "safety_info": "WARNING: Potentially dangerous. Keep distance, do not run. Make yourself appear larger if approached.",
            "conservation_status": "LC",
            "is_dangerous": True
        },
        "fox": {
            "is_animal": True,
            "common_name": "Red Fox",
            "scientific_name": "Vulpes vulpes",
            "description": "A small to medium-sized omnivorous canid with reddish fur.",
            "habitat": "Diverse habitats including forests, grasslands, and urban areas.",
            "behavior": "Solitary hunter, primarily nocturnal, opportunistic feeder.",
            "safety_info": "Generally avoids humans. May carry rabies, do not approach.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "raccoon": {
            "is_animal": True,
            "common_name": "Raccoon",
            "scientific_name": "Procyon lotor",
            "description": "A medium-sized mammal with a distinctive black mask and ringed tail.",
            "habitat": "Forests, marshes, and urban areas across North America.",
            "behavior": "Nocturnal, highly adaptable, known for dexterous front paws.",
            "safety_info": "May carry rabies and other diseases. Do not feed or approach. Secure garbage bins.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "cow": {
            "is_animal": True,
            "common_name": "Domestic Cattle",
            "scientific_name": "Bos taurus",
            "description": "Large domesticated ungulate raised for milk and meat.",
            "habitat": "Domesticated, found on farms worldwide.",
            "behavior": "Herd animals, generally docile but can be protective of calves.",
            "safety_info": "Usually safe but can be dangerous if agitated. Give space to mothers with calves.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "horse": {
            "is_animal": True,
            "common_name": "Horse",
            "scientific_name": "Equus caballus",
            "description": "A large domesticated hoofed mammal used for riding and work.",
            "habitat": "Domesticated, found worldwide on farms and ranches.",
            "behavior": "Social herd animals, can be trained for various tasks.",
            "safety_info": "Approach calmly from the side. Avoid sudden movements. Can kick if startled.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "sheep": {
            "is_animal": True,
            "common_name": "Domestic Sheep",
            "scientific_name": "Ovis aries",
            "description": "A domesticated ruminant mammal raised for wool and meat.",
            "habitat": "Domesticated, found on farms and pastures worldwide.",
            "behavior": "Flock animals with strong herding instinct, generally docile.",
            "safety_info": "Generally harmless. Rams may be aggressive during breeding season.",
            "conservation_status": "LC",
            "is_dangerous": False
        },
        "zebra": {
            "is_animal": True,
            "common_name": "Plains Zebra",
            "scientific_name": "Equus quagga",
            "description": "An African equid with distinctive black and white stripes.",
            "habitat": "African grasslands and savannas.",
            "behavior": "Social herd animals, can be aggressive when threatened.",
            "safety_info": "Wild animals - maintain safe distance. Can bite and kick powerfully.",
            "conservation_status": "NT",
            "is_dangerous": True
        },
        "giraffe": {
            "is_animal": True,
            "common_name": "Giraffe",
            "scientific_name": "Giraffa camelopardalis",
            "description": "The tallest land animal, with a very long neck and legs.",
            "habitat": "African savannas and open woodlands.",
            "behavior": "Herbivorous, gentle but can be dangerous if threatened.",
            "safety_info": "Keep safe distance. Powerful kicks can be fatal. Do not approach or startle.",
            "conservation_status": "VU",
            "is_dangerous": True
        },
        "squirrel": {
            "is_animal": True,
            "common_name": "Gray Squirrel",
            "scientific_name": "Sciurus carolinensis",
            "description": "A small to medium-sized rodent with a bushy tail.",
            "habitat": "Forests, parks, and urban areas.",
            "behavior": "Diurnal, arboreal, stores food for winter, territorial.",
            "safety_info": "Generally harmless but may bite if handled. Can carry diseases.",
            "conservation_status": "LC",
            "is_dangerous": False
        }
    }
    
    # Behavior variations for more realistic descriptions
    BEHAVIORS = [
        "walking through the area",
        "standing alert and observing",
        "searching for food",
        "passing by the camera",
        "moving slowly across the frame",
        "appearing cautious",
        "grazing peacefully",
        "investigating the surroundings"
    ]
    
    def __init__(self):
        """Initialize mock VLM analyzer"""
        pass
    
    def analyze(self, detected_class: str, confidence: float = 0.85) -> Dict:
        """
        Analyze detected class and return wildlife information
        
        Args:
            detected_class: YOLO detection class name
            confidence: Detection confidence (optional, for context)
            
        Returns:
            Dictionary matching ai_module.py Wildlife model
        """
        # Get template for this class, or use a generic template
        template = self.WILDLIFE_TEMPLATES.get(detected_class, {
            "is_animal": True,
            "common_name": detected_class.title(),
            "scientific_name": None,
            "description": f"A {detected_class} detected by the system.",
            "habitat": "Information not available.",
            "behavior": random.choice(self.BEHAVIORS),
            "safety_info": "Maintain safe distance and observe from afar.",
            "conservation_status": None,
            "is_dangerous": False
        })
        
        # Create a copy to avoid modifying the template
        result = template.copy()
        
        # Add some variety to the behavior description
        if result.get("behavior") and not result["behavior"].startswith("WARNING") and not result["behavior"].startswith("DANGER"):
            behavior_variation = random.choice(self.BEHAVIORS)
            result["description"] = f"{result['description']} Currently {behavior_variation}."
        
        return result
    
    async def analyze_async(self, detected_class: str, confidence: float = 0.85) -> Dict:
        """
        Async version of analyze (simulates API delay)
        
        Args:
            detected_class: YOLO detection class name
            confidence: Detection confidence
            
        Returns:
            Dictionary matching ai_module.py Wildlife model
        """
        # Simulate VLM processing time (0.5-2 seconds)
        import asyncio
        await asyncio.sleep(random.uniform(0.5, 2.0))
        
        return self.analyze(detected_class, confidence)
    
    def is_dangerous(self, detected_class: str) -> bool:
        """Quick check if an animal is dangerous"""
        template = self.WILDLIFE_TEMPLATES.get(detected_class, {})
        return template.get("is_dangerous", False)

