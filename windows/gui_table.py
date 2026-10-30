"""Visual cell adornments over a native, keyboard-navigable ttk Treeview.

The underlying Treeview retains all six textual values for accessibility and
selection. Adornments never invent enrollment or receiver visibility state.
"""
import tkinter as tk


class TableCells:
    def __init__(self, window):
        self.window = window
        self.table = window.table
        self.widgets = []
        self.pending = False
        for event in ('<Configure>', '<<TreeviewSelect>>', '<KeyRelease>', '<ButtonRelease-1>', '<FocusIn>', '<FocusOut>'):
            self.table.bind(event, self.schedule, add='+')

    def schedule(self, event=None):
        if not self.pending:
            self.pending = True
            self.table.after_idle(self.draw)

    def select(self, item, toggle=False):
        self.table.selection_set(item)
        self.table.focus(item)
        self.table.focus_set()
        if toggle and not self.window.busy:
            self.window.toggle_public()

    def draw(self):
        self.pending = False
        for widget in self.widgets:
            widget.destroy()
        self.widgets.clear()
        scale = self.window.ui_scale
        selected = self.table.selection()
        for item in self.table.get_children():
            values = self.table.item(item, 'values')
            for column in ('name', 'class', 'level', 'enrolled', 'public'):
                box = self.table.bbox(item, column)
                if not box:
                    continue
                x, y, width, height = box
                # A partially scrolled cell must never paint over an adjacent cell.
                if x < 0 or x + width > self.table.winfo_width():
                    continue
                bg = (getattr(self.window, 'TABLE_SELECTED', '#E7D4A4') if item in selected
                      else getattr(self.window, 'TABLE_BG', 'white'))
                canvas = tk.Canvas(self.table, background=bg, highlightthickness=0,
                                   width=width, height=height, takefocus=False)
                canvas.place(x=x, y=y, width=width, height=height)
                self.widgets.append(canvas)
                cy, pad = height / 2, 12 * scale
                font = ('Segoe UI', 11, 'bold' if column in ('name', 'level') else 'normal')
                color = getattr(self.window, 'TABLE_TEXT', '#302619')
                text = values[('name', 'realm', 'class', 'level', 'enrolled', 'public').index(column)]
                toggle = False
                if column == 'name':
                    if self.table.focus() == item and self.table.focus_get() == self.table:
                        canvas.create_rectangle(1, 1, width-1, height-1, outline='#785322')
                    canvas.create_text(pad, cy, text=text, anchor='w', fill=color, font=font)
                elif column == 'class':
                    key = str(text).upper().replace(' ', '').replace('_', '')
                    icon = self.window.class_images.get(key, self.window.class_images['UNKNOWN'])
                    canvas.create_image(pad, cy, image=icon, anchor='w')
                    canvas.create_text(pad + icon.width() + 10 * scale, cy,
                                       text=str(text).replace('_', ' ').title(), anchor='w', fill=color, font=font)
                elif column == 'level':
                    canvas.create_text(width / 2, cy, text=text, fill=color, font=font)
                elif column == 'enrolled':
                    yes = text == '✓ Yes'
                    r, cx = 10 * scale, max(pad + 10 * scale, width / 2 - 25 * scale)
                    color = '#008A16' if yes else '#7B8492'
                    canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline=color)
                    canvas.create_text(cx, cy, text='✓' if yes else '×', fill='white', font=font)
                    canvas.create_text(cx+18*scale, cy, text='Yes' if yes else 'No', anchor='w', fill=color, font=font)
                else:
                    known = text in ('Shown', 'Hidden')
                    shown = text == 'Shown'
                    toggle = known
                    left, right = pad + 10*scale, pad + 34*scale
                    canvas.create_line(left, cy, right, cy, width=24*scale, capstyle='round',
                                       fill='#785322' if shown else '#7B8492' if known else '#CBD5E1')
                    knob = right if shown else left
                    r = 9*scale
                    canvas.create_oval(knob-r, cy-r, knob+r, cy+r, fill='white', outline='white')
                    canvas.create_text(pad+54*scale, cy, text='Visible' if shown else text,
                                       anchor='w', fill=color if known else '#706047', font=font)
                canvas.bind('<Button-1>', lambda event, row=item, switch=toggle: self.select(row, switch))
                canvas.bind('<MouseWheel>', lambda event: self.table.yview_scroll(-1 if event.delta > 0 else 1, 'units'))
