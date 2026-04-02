import logging

logger = logging.getLogger(__name__)
# CARGO_GG ProcessedMistakes.py


class ProcessedMistakes:
    # raw_mistakes a list of Step objects 
    # Steps with transformation_to_next_step identified as erroneous)
    def __init__(self, raw_mistakes, print_flag=False):
        self.print_flag = print_flag
        self._configure_logger()
        self.raw_mistakes = raw_mistakes
        logger.debug("ProcessedMistakes init: raw_count=%d", len(raw_mistakes))
        self.processed_mistakes = self.process(raw_mistakes)
        logger.info("%s", self)

    def process(self, raw_mistakes):
        # remove Mathpix mistake, Mathpix ramification mistake
        processed = []

        for mistake_step in raw_mistakes:
            T = mistake_step.transformation_to_next_step

            # skip terminal / missing transformations
            if T is None:
                continue

            # skip mathpix ramification raw_mistakes
            if mistake_step.prev:
                prev_T = mistake_step.prev.transformation_to_next_step
                if prev_T and prev_T.mistake_type == "Mathpix Mistake":
                    mistake_step.transformation_to_next_step = None
                    continue

            # skip mathpix reading raw_mistakes
            if T.mistake_type == "Mathpix Mistake":
                mistake_step.transformation_to_next_step = None
                continue
            

            processed.append(mistake_step)

        return processed
    
    def __iter__(self):
        return iter(self.processed_mistakes)

    def __len__(self):
        return len(self.processed_mistakes)

    def __repr__(self):
        return f"ProcessedMistakes(n={len(self.processed_mistakes)})"

    def summary(self):
        summaries = []
        for step in self.processed_mistakes:
            T = getattr(step, "transformation_to_next_step", None)
            if T and getattr(T, "mistake_obj", None) and getattr(T.mistake_obj, "type", None):
                summaries.append(str(T.mistake_obj.type))
                continue
            if T and getattr(T, "mistake_type", None):
                summaries.append(str(T.mistake_type))
                continue
            raw = getattr(step, "raw_step", None)
            summaries.append(raw if raw is not None else "Unknown mistake")
        return summaries

    def _configure_logger(self):
        if self.print_flag:
            logger.setLevel(logging.INFO)
        else:
            logger.setLevel(logging.CRITICAL + 1)
