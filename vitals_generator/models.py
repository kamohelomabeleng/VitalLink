import random

class RandomWalkVital:
    """
    Simulates a physiological vital sign (like Heart Rate or SpO2).
    It uses a 'random walk' so values drift smoothly instead of jumping randomly.
    """
    def __init__(self, min_baseline: float, max_baseline: float, max_step: float = 2.0, is_float: bool = False):
        self.is_float = is_float
        self.max_step = max_step
        
        # Start at a random point within the normal baseline
        start_val = random.uniform(min_baseline, max_baseline)
        self.current_value = start_val if is_float else round(start_val)
        
        # Keep track of where the patient "normally" sits
        self.baseline_center = (min_baseline + max_baseline) / 2

    def generate_next(self) -> float | int:
        """
        Calculates the next reading by taking the current value and adding a small random step.
        """
        # Pick a random step between -max_step and +max_step
        step = random.uniform(-self.max_step, self.max_step)
        
        # Add the step to the current value
        self.current_value += step
        
        # Pull the value gently back towards the baseline center 
        # (This prevents the heart rate from drifting off to 0 or 300 over time)
        pull_to_center = (self.baseline_center - self.current_value) * 0.1
        self.current_value += pull_to_center

        if self.is_float:
            return round(self.current_value, 1)
        else:
            return round(self.current_value)
