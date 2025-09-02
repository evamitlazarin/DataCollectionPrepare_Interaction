"""
run_demo.py

Example showing how to collect interaction data and produce a prepared
per-user feature table. Run with:  python run_demo.py
"""

from interaction_data import DataCollectionPrepare_Interaction


def main():
    dc = DataCollectionPrepare_Interaction(db_url="sqlite:///interactions.db")

    # --- collection ---
    alice = dc.get_or_create_user("alice")
    bob = dc.get_or_create_user("bob")

    dc.log_click(alice, element="lesson_1_next", page="/lesson/1")
    dc.log_click(alice, element="hint_button", page="/lesson/1")
    dc.log_reading_time(alice, content_id="lesson_1", seconds=120.5)
    dc.log_answer(alice, exercise_id="ex_1", answer="42",
                  is_correct=True, response_time=8.3)
    dc.log_answer(alice, exercise_id="ex_2", answer="wrong",
                  is_correct=False, response_time=15.0)

    dc.log_click(bob, element="lesson_1_next", page="/lesson/1")
    dc.log_reading_time(bob, content_id="lesson_1", seconds=45.0)
    dc.log_answer(bob, exercise_id="ex_1", answer="42",
                  is_correct=True, response_time=5.1)

    # Bulk insert example
    dc.bulk_load(
        [
            {"user_id": bob, "content_id": "lesson_2", "seconds": 200.0},
            {"user_id": alice, "content_id": "lesson_2", "seconds": 95.0},
        ],
        kind="reading",
    )

    # --- preparation ---
    prepared = dc.prepare()
    print("\nPrepared per-user feature table:\n")
    print(prepared.to_string(index=False))

    # Optionally export
    prepared.to_csv("prepared_features.csv", index=False)
    print("\nSaved -> prepared_features.csv")


if __name__ == "__main__":
    main()
