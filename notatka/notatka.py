from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.gridlayout import GridLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.animation import Animation
from kivy.graphics import Color, RoundedRectangle, Rectangle
import os

NOTES_FILE = "notes.txt"

def load_notes():
    if not os.path.exists(NOTES_FILE):
        return []
    notes = []
    with open(NOTES_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "|" in line:
                text, tags = line.split("|", 1)
                tags = tags.split(",") if tags else []
            else:
                text, tags = line, []
            notes.append({"text": text, "tags": tags})
    return notes

def save_notes(notes):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
        for n in notes:
            f.write(f"{n['text']}|{','.join(n['tags'])}\n")

# Диалог добавления/редактирования заметки
class NoteDialog(Popup):
    def __init__(self, note=None, on_save=None, **kwargs):
        super().__init__(**kwargs)
        self.title = "Редагування замітки" if note else "Створити замітку"
        self.size_hint = (0.85, 0.55)
        self.auto_dismiss = False
        self.on_save = on_save
        self.note = note

        layout = BoxLayout(orientation="vertical", spacing=12, padding=12)

        self.text_input = TextInput(text=note["text"] if note else "", multiline=True, hint_text="Текст замітки")
        self.tags_input = TextInput(text=",".join(note["tags"]) if note else "", hint_text="Теги через кому")

        layout.add_widget(self.text_input)
        layout.add_widget(self.tags_input)

        btn_layout = BoxLayout(size_hint_y=None, height=45, spacing=10)
        save_btn = Button(text="Зберегти", background_normal='', background_color=(0.17,0.45,1,1), color=(1,1,1,1))
        cancel_btn = Button(text="Відмінити", background_normal='', background_color=(0.5,0.5,0.5,1), color=(1,1,1,1))
        save_btn.bind(on_release=self.save)
        cancel_btn.bind(on_release=lambda *a: self.dismiss())
        btn_layout.add_widget(cancel_btn)
        btn_layout.add_widget(save_btn)

        layout.add_widget(btn_layout)
        self.add_widget(layout)

    def save(self, *args):
        text = self.text_input.text.strip()
        tags = [t.strip() for t in self.tags_input.text.split(",") if t.strip()]
        if self.on_save:
            self.on_save({"text": text, "tags": tags})
        self.dismiss()

# Карточка заметки с дизайном
class NoteCard(FloatLayout):
    def __init__(self, note, on_edit, on_delete, **kwargs):
        super().__init__(**kwargs)
        self.size_hint_y = None
        self.height = 90
        self.note = note

        # Фон карточки
        with self.canvas.before:
            Color(0.15,0.15,0.15,1)
            self.rect = RoundedRectangle(radius=[12], pos=self.pos, size=self.size)
        self.bind(pos=self.update_rect, size=self.update_rect)

        # Текст и теги
        self.label = Label(
            text=self.format_text(note),
            markup=True,
            valign="top",
            halign="left",
            text_size=(self.width - 140, None),
            size_hint=(None, None),
            pos=(15,15)
        )
        self.label.bind(texture_size=self.label.setter("size"))
        self.add_widget(self.label)

        # Кнопки редактирования и удаления
        edit_btn = Button(text="✎", size_hint=(None,None), size=(50,40), pos=(self.width - 100,25),
                          background_normal='', background_color=(0.17,0.45,1,1), color=(1,1,1,1))
        delete_btn = Button(text="🗑", size_hint=(None,None), size=(50,40), pos=(self.width - 50,25),
                            background_normal='', background_color=(1,0.2,0.2,1), color=(1,1,1,1))
        edit_btn.bind(on_release=lambda *a: on_edit(note))
        delete_btn.bind(on_release=lambda *a: on_delete(note))
        self.add_widget(edit_btn)
        self.add_widget(delete_btn)

        self.bind(size=self.update_buttons, pos=self.update_buttons)

        # Анимация появления
        self.opacity = 0
        self.scale = 0.9
        anim = Animation(opacity=1, scale=1, duration=0.35)
        anim.start(self)

    def format_text(self, note):
        if note["tags"]:
            tags_str = " ".join([f"[color=#2B74FF]#{t}[/color]" for t in note["tags"]])
        else:
            tags_str = ""
        return f"{note['text']}\n{tags_str}"

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

    def update_buttons(self, *args):
        self.children[1].pos = (self.width - 100, 25)
        self.children[0].pos = (self.width - 50, 25)
        self.label.text_size = (self.width - 140, None)

# Основное приложение
class NotesApp(App):
    def build(self):
        self.notes = load_notes()
        self.filtered_notes = self.notes.copy()

        root = FloatLayout()

        # Фоновое изображение
        with root.canvas.before:
            self.bg_rect = Rectangle(source='background.png', pos=root.pos, size=root.size)

        # Обновляем размер и позицию фона при изменении окна
        def update_bg_rect(instance, value):
            self.bg_rect.pos = instance.pos
            self.bg_rect.size = instance.size
        root.bind(pos=update_bg_rect, size=update_bg_rect)

        # Основной лэйаут UI поверх фона
        main_layout = BoxLayout(orientation="vertical", spacing=6, padding=6)
        root.add_widget(main_layout)

        self.search = TextInput(hint_text="Пошук...", size_hint_y=None, height=45,
                                background_normal='', background_color=(0.2,0.2,0.2,0.7), foreground_color=(1,1,1,1))
        self.search.bind(text=self.filter_notes)
        main_layout.add_widget(self.search)

        self.scroll = ScrollView()
        self.list_layout = GridLayout(cols=1, spacing=8, size_hint_y=None)
        self.list_layout.bind(minimum_height=self.list_layout.setter("height"))
        self.scroll.add_widget(self.list_layout)
        main_layout.add_widget(self.scroll)

        add_btn = Button(text="Додати замітку", size_hint_y=None, height=50,
                         background_normal='', background_color=(0.17,0.45,1,0.8), color=(1,1,1,1))
        add_btn.bind(on_release=self.add_note)
        main_layout.add_widget(add_btn)

        self.render_notes()
        return root

    def render_notes(self):
        self.list_layout.clear_widgets()
        for n in self.filtered_notes:
            card = NoteCard(n, on_edit=self.edit_note, on_delete=self.delete_note)
            self.list_layout.add_widget(card)

    def filter_notes(self, instance, value):
        q = value.lower()
        self.filtered_notes = [
            n for n in self.notes
            if q in n["text"].lower() or any(q in t.lower() for t in n["tags"])
        ]
        self.render_notes()

    def add_note(self, *args):
        def save_callback(data):
            self.notes.append(data)
            save_notes(self.notes)
            self.filtered_notes = self.notes.copy()
            self.render_notes()
        NoteDialog(on_save=save_callback).open()

    def edit_note(self, note):
        NoteDialog(note=note, on_save=lambda data: self.update_note(note, data)).open()

    def update_note(self, old_note, new_data):
        old_note.update(new_data)
        save_notes(self.notes)
        self.render_notes()

    def delete_note(self, note):
        self.notes.remove(note)
        save_notes(self.notes)
        self.filtered_notes = self.notes.copy()
        self.render_notes()


if __name__ == "__main__":
    NotesApp().run()
