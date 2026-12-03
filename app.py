import db
import ui


def main():
    db.init_db()
    ui.run_ui()


if __name__ == "__main__":
    main()