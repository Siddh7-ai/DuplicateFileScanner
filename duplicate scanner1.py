import os
import hashlib
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont
try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

try:
    from pdf2image import convert_from_path
except ImportError:
    convert_from_path = None

try:
    from docx import Document
except ImportError:
    Document = None
#import fitz  # PyMuPDF for PDF preview
import shutil

# Global variables
current_user = None
selected_path = None
duplicates_list = []
check_vars = []


def get_app_data_dir():
    appdata_root = os.getenv("LOCALAPPDATA") or os.path.expanduser("~")
    app_dir = os.path.join(appdata_root, "DuplicateFileScanner")
    try:
        os.makedirs(app_dir, exist_ok=True)
        return app_dir
    except OSError:
        # Fallback to script directory if appdata cannot be created.
        script_dir = os.path.dirname(os.path.abspath(__file__))
        os.makedirs(script_dir, exist_ok=True)
        return script_dir


APP_DATA_DIR = get_app_data_dir()
USERS_FILE = os.path.join(APP_DATA_DIR, "users.txt")
USER_INFO_FILE = os.path.join(APP_DATA_DIR, "user_info.txt")

# Function to calculate MD5 hash of a file
def calculate_md5(file_path):
    hash_md5 = hashlib.md5()
    try:
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except (PermissionError, OSError):
        return None

# Function to scan for duplicates
def scan_duplicates():
    global selected_path, duplicates_list
    if not selected_path:
        messagebox.showwarning("Warning", "Please select a file or folder first!")
        return

    # Create progress window
    progress_window = tk.Toplevel()
    progress_window.title("Scanning Progress")
    progress_window.geometry("400x150")
    progress_window.resizable(False, False)
    
    # Center the progress window
    window_width = progress_window.winfo_reqwidth()
    window_height = progress_window.winfo_reqheight()
    position_right = int(progress_window.winfo_screenwidth()/2 - window_width/2)
    position_down = int(progress_window.winfo_screenheight()/2 - window_height/2)
    progress_window.geometry(f"+{position_right}+{position_down}")
    
    progress_label = tk.Label(progress_window, text="Scanning for duplicates...", font=("Helvetica", 12))
    progress_label.pack(pady=10)
    
    progress = ttk.Progressbar(progress_window, orient="horizontal", length=300, mode="determinate")
    progress.pack(pady=10)
    
    progress_window.update()

    duplicates_list = []
    total_files = 0
    processed_files = 0
    
    if os.path.isfile(selected_path):
        # Single file selected
        target_hash = calculate_md5(selected_path)
        if target_hash is None:
            progress_window.destroy()
            messagebox.showerror("Error", "Cannot access the selected file.")
            return
        folder_path = os.path.dirname(selected_path)
        
        # Count total files for progress bar
        for root, _, files in os.walk(folder_path):
            total_files += len(files)
        
        for root, _, files in os.walk(folder_path):
            for file in files:
                file_path = os.path.join(root, file)
                if file_path == selected_path:
                    continue
                file_hash = calculate_md5(file_path)
                if file_hash and file_hash == target_hash:
                    duplicates_list.append((selected_path, file_path))
                
                processed_files += 1
                progress['value'] = (processed_files / total_files) * 100 if total_files else 0
                progress_window.update()
    else:
        # Folder selected
        hash_dict = {}
        
        # Count total files for progress bar
        for root, _, files in os.walk(selected_path):
            total_files += len(files)
        
        for root, _, files in os.walk(selected_path):
            for file in files:
                file_path = os.path.join(root, file)
                file_hash = calculate_md5(file_path)
                if not file_hash:
                    continue
                if file_hash in hash_dict:
                    duplicates_list.append((hash_dict[file_hash], file_path))
                else:
                    hash_dict[file_hash] = file_path
                
                processed_files += 1
                progress['value'] = (processed_files / total_files) * 100 if total_files else 0
                progress_window.update()

    progress_window.destroy()

    if not duplicates_list:
        messagebox.showinfo("No Duplicates", "No duplicates found! 🎉")
        browse_page()
    else:
        show_duplicates_page()

# Function to delete selected files
def delete_files():
    global duplicates_list
    selected_files = []
    for i, (original, duplicate) in enumerate(duplicates_list):
        if check_vars[i*2].get():
            selected_files.append(original)
        if check_vars[i*2+1].get():
            selected_files.append(duplicate)
    
    if not selected_files:
        messagebox.showwarning("Warning", "No files selected!")
        return

    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete the selected files?")
    if confirm:
        for file_path in selected_files:
            try:
                os.remove(file_path)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to delete {file_path}: {e}")
        messagebox.showinfo("Success", "Selected files deleted successfully! 🗑️")
        browse_page()

# Function to move selected files
def move_files():
    global duplicates_list
    selected_files = []
    for i, (original, duplicate) in enumerate(duplicates_list):
        if check_vars[i*2].get():
            selected_files.append(original)
        if check_vars[i*2+1].get():
            selected_files.append(duplicate)
    
    if not selected_files:
        messagebox.showwarning("Warning", "No files selected!")
        return

    dest_folder = filedialog.askdirectory(title="Select destination folder")
    if not dest_folder:
        return

    for file_path in selected_files:
        try:
            shutil.move(file_path, os.path.join(dest_folder, os.path.basename(file_path)))
        except Exception as e:
            messagebox.showerror("Error", f"Failed to move {file_path}: {e}")
    
    messagebox.showinfo("Success", "Selected files moved successfully! 🚚")
    browse_page()

# Function to handle checkbox selection
def handle_checkbox_selection(index):
    if check_vars[index].get():
        show_preview_page(duplicates_list[index // 2][index % 2])

# Function to show preview of a file
def show_preview_page(file_path):
    preview_window = tk.Toplevel()
    preview_window.title("File Preview")
    preview_window.geometry("800x600")
    preview_window.configure(bg="#f0f2f5")
    
    # Center the preview window
    window_width = preview_window.winfo_reqwidth()
    window_height = preview_window.winfo_reqheight()
    position_right = int(preview_window.winfo_screenwidth()/2 - window_width/2)
    position_down = int(preview_window.winfo_screenheight()/2 - window_height/2)
    preview_window.geometry(f"+{position_right}+{position_down}")

    # Header frame
    header_frame = tk.Frame(preview_window, bg="#2c3e50", height=60)
    header_frame.pack(fill="x")
    
    title_label = tk.Label(header_frame, text="File Preview", font=("Helvetica", 16, "bold"), 
                          fg="white", bg="#2c3e50")
    title_label.pack(pady=15)
    
    # Main content frame
    content_frame = tk.Frame(preview_window, bg="#f0f2f5", padx=20, pady=20)
    content_frame.pack(fill="both", expand=True)
    
    # File info
    file_info_frame = tk.Frame(content_frame, bg="#ffffff", bd=1, relief="solid", padx=10, pady=10)
    file_info_frame.pack(fill="x", pady=(0, 20))
    
    file_name_label = tk.Label(file_info_frame, text=f"File: {os.path.basename(file_path)}", 
                              font=("Helvetica", 12), bg="#ffffff", anchor="w")
    file_name_label.pack(fill="x")
    
    file_path_label = tk.Label(file_info_frame, text=f"Location: {file_path}", 
                              font=("Helvetica", 10), fg="#666", bg="#ffffff", anchor="w")
    file_path_label.pack(fill="x")
    
    # Preview area
    preview_area = tk.Frame(content_frame, bg="#ffffff", bd=1, relief="solid")
    preview_area.pack(fill="both", expand=True)
    
    scrollbar = tk.Scrollbar(preview_area)
    scrollbar.pack(side="right", fill="y")
    
    preview_canvas = tk.Canvas(preview_area, bg="#ffffff", yscrollcommand=scrollbar.set)
    preview_canvas.pack(side="left", fill="both", expand=True)
    
    scrollbar.config(command=preview_canvas.yview)
    
    preview_frame = tk.Frame(preview_canvas, bg="#ffffff")
    preview_canvas.create_window((0, 0), window=preview_frame, anchor="nw")
    
    def on_frame_configure(event):
        preview_canvas.configure(scrollregion=preview_canvas.bbox("all"))
    
    preview_frame.bind("<Configure>", on_frame_configure)
    
    try:
        if file_path.endswith(".pdf"):
            # Convert PDF to image using pdf2image
            if convert_from_path is None:
                raise RuntimeError("pdf2image is not installed.")
            images = convert_from_path(file_path, first_page=1, last_page=1)
            img = images[0].resize((700, 500), Image.LANCZOS)
            img_tk = ImageTk.PhotoImage(img)
            preview_label = tk.Label(preview_frame, image=img_tk, bg="#ffffff")
            preview_label.image = img_tk
            preview_label.pack(pady=20)
        elif file_path.endswith((".jpg", ".jpeg", ".png", ".gif")):
            # Preview image files
            if Image is None or ImageTk is None:
                raise RuntimeError("Pillow is not installed.")
            img = Image.open(file_path)
            img.thumbnail((700, 500), Image.LANCZOS)
            img_tk = ImageTk.PhotoImage(img)
            preview_label = tk.Label(preview_frame, image=img_tk, bg="#ffffff")
            preview_label.image = img_tk
            preview_label.pack(pady=20)
        elif file_path.endswith(".docx"):
            # Preview DOCX using python-docx
            if Document is None:
                raise RuntimeError("python-docx is not installed.")
            doc = Document(file_path)
            content = "\n".join([para.text for para in doc.paragraphs])
            preview_text = tk.Text(preview_frame, wrap="word", bg="#ffffff", fg="#333", 
                                 font=("Helvetica", 12), padx=10, pady=10)
            preview_text.insert("1.0", content)
            preview_text.config(state="disabled")
            preview_text.pack(fill="both", expand=True, padx=10, pady=10)
        else:
            # Preview text files
            with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
                content = file.read()
                preview_text = tk.Text(preview_frame, wrap="word", bg="#ffffff", fg="#333", 
                                 font=("Helvetica", 12), padx=10, pady=10)
            preview_text.insert("1.0", content)
            preview_text.config(state="disabled")
            preview_text.pack(fill="both", expand=True, padx=10, pady=10)
    except Exception as e:
        error_label = tk.Label(preview_frame, text=f"Cannot preview this file type\nError: {str(e)}", 
                             font=("Helvetica", 12), fg="red", bg="#ffffff")
        error_label.pack(pady=50)

    # Button frame
    button_frame = tk.Frame(content_frame, bg="#f0f2f5", pady=10)
    button_frame.pack(fill="x")
    
    edit_button = tk.Button(button_frame, text="✏️ Edit File", bg="#3498db", fg="white", 
                          font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                          command=lambda: edit_file(file_path))
    edit_button.pack(side="left", padx=5)
    
    delete_button = tk.Button(button_frame, text="🗑️ Delete File", bg="#e74c3c", fg="white", 
                            font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                            command=lambda: delete_file(file_path, preview_window))
    delete_button.pack(side="left", padx=5)
    
    move_button = tk.Button(button_frame, text="🚚 Move File", bg="#2ecc71", fg="white", 
                          font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                          command=lambda: move_single_file(file_path, preview_window))
    move_button.pack(side="left", padx=5)
    
    close_button = tk.Button(button_frame, text="✕ Close", bg="#95a5a6", fg="white", 
                           font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                           command=preview_window.destroy)
    close_button.pack(side="right", padx=5)

# Function to move a single file
def move_single_file(file_path, window):
    dest_folder = filedialog.askdirectory(title="Select destination folder")
    if not dest_folder:
        return
    
    try:
        shutil.move(file_path, os.path.join(dest_folder, os.path.basename(file_path)))
        messagebox.showinfo("Success", "File moved successfully! 🚚")
        window.destroy()
        browse_page()
    except Exception as e:
        messagebox.showerror("Error", f"Failed to move file: {e}")

# Function to edit a file
def edit_file(file_path):
    edit_window = tk.Toplevel()
    edit_window.title("Edit File")
    edit_window.geometry("800x600")
    edit_window.configure(bg="#f0f2f5")
    
    # Center the edit window
    window_width = edit_window.winfo_reqwidth()
    window_height = edit_window.winfo_reqheight()
    position_right = int(edit_window.winfo_screenwidth()/2 - window_width/2)
    position_down = int(edit_window.winfo_screenheight()/2 - window_height/2)
    edit_window.geometry(f"+{position_right}+{position_down}")

    # Header frame
    header_frame = tk.Frame(edit_window, bg="#2c3e50", height=60)
    header_frame.pack(fill="x")
    
    title_label = tk.Label(header_frame, text=f"Editing: {os.path.basename(file_path)}", 
                          font=("Helvetica", 14, "bold"), fg="white", bg="#2c3e50")
    title_label.pack(pady=15)
    
    # Main content frame
    content_frame = tk.Frame(edit_window, bg="#f0f2f5", padx=20, pady=20)
    content_frame.pack(fill="both", expand=True)
    
    try:
        if file_path.endswith(".docx"):
            if Document is None:
                messagebox.showerror("Error", "python-docx is not installed.")
                edit_window.destroy()
                return
            doc = Document(file_path)
            content = "\n".join([para.text for para in doc.paragraphs])
        else:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as file:
                content = file.read()

        edit_text = tk.Text(content_frame, wrap="word", bg="#ffffff", fg="#333", 
                           font=("Consolas", 12), padx=10, pady=10)
        scrollbar = tk.Scrollbar(content_frame, command=edit_text.yview)
        scrollbar.pack(side="right", fill="y")
        edit_text.config(yscrollcommand=scrollbar.set)
        edit_text.pack(fill="both", expand=True)
        edit_text.insert("1.0", content)

        # Button frame
        button_frame = tk.Frame(content_frame, bg="#f0f2f5", pady=10)
        button_frame.pack(fill="x")
        
        save_button = tk.Button(button_frame, text="💾 Save", bg="#2ecc71", fg="white", 
                              font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                              command=lambda: save_file(file_path, edit_text, edit_window))
        save_button.pack(side="left", padx=5)
        
        cancel_button = tk.Button(button_frame, text="✕ Cancel", bg="#95a5a6", fg="white", 
                                font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=5,
                                command=edit_window.destroy)
        cancel_button.pack(side="right", padx=5)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to edit file: {e}")
        edit_window.destroy()

# Function to save edited file
def save_file(file_path, edit_text, window):
    content = edit_text.get("1.0", "end-1c")
    try:
        if file_path.endswith(".docx"):
            if Document is None:
                messagebox.showerror("Error", "python-docx is not installed.")
                return
            doc = Document()
            for line in content.split("\n"):
                doc.add_paragraph(line)
            doc.save(file_path)
        else:
            with open(file_path, "w", encoding="utf-8") as file:
                file.write(content)
        messagebox.showinfo("Success", "File saved successfully! 📂")
        window.destroy()
        browse_page()
    except Exception as e:
        messagebox.showerror("Error", f"Failed to save file: {e}")

# Function to delete a single file
def delete_file(file_path, window):
    confirm = messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this file?")
    if confirm:
        try:
            os.remove(file_path)
            messagebox.showinfo("Success", "File deleted successfully! 🗑️")
            window.destroy()
            browse_page()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete file: {e}")

# Function to show duplicates page
def show_duplicates_page():
    global check_vars
    clear_frame()

    # Header frame
    header_frame = tk.Frame(root, bg="#2c3e50", height=80)
    header_frame.pack(fill="x")
    
    title_label = tk.Label(header_frame, text="Duplicate Files Found", font=("Helvetica", 18, "bold"), 
                          fg="white", bg="#2c3e50")
    title_label.pack(pady=20)
    
    # Main content frame
    content_frame = tk.Frame(root, bg="#f0f2f5")
    content_frame.pack(fill="both", expand=True, padx=20, pady=20)
    
    # Create a canvas and scrollbar for the results
    canvas = tk.Canvas(content_frame, bg="#f0f2f5", highlightthickness=0)
    scrollbar = tk.Scrollbar(content_frame, orient="vertical", command=canvas.yview)
    scrollable_frame = tk.Frame(canvas, bg="#f0f2f5")

    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")
        )
    )

    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    check_vars = []
    for i, (original, duplicate) in enumerate(duplicates_list):
        # Card frame for each duplicate pair
        card_frame = tk.Frame(scrollable_frame, bg="#ffffff", bd=1, relief="solid", 
                             padx=15, pady=15, highlightbackground="#ecf0f1", 
                             highlightthickness=1)
        card_frame.pack(fill="x", padx=5, pady=10)
        
        # Group label
        group_label = tk.Label(card_frame, text=f"Duplicate Group {i+1}", 
                              font=("Helvetica", 12, "bold"), bg="#ffffff", fg="#2c3e50")
        group_label.pack(anchor="w", pady=(0, 10))
        
        var_original = tk.BooleanVar()
        var_duplicate = tk.BooleanVar()
        check_vars.extend([var_original, var_duplicate])

        # Original file
        original_frame = tk.Frame(card_frame, bg="#ffffff")
        original_frame.pack(fill="x", pady=5)
        
        checkbox_original = tk.Checkbutton(original_frame, text="Original:", 
                                         variable=var_original, bg="#ffffff", 
                                         fg="#2c3e50", font=("Helvetica", 11),
                                         command=lambda idx=i*2: handle_checkbox_selection(idx))
        checkbox_original.pack(side="left", padx=(0, 10))
        
        original_label = tk.Label(original_frame, text=original, font=("Helvetica", 11), 
                                bg="#ffffff", fg="#7f8c8d", anchor="w", width=70)
        original_label.pack(side="left", fill="x", expand=True)
        
        preview_btn_original = tk.Button(original_frame, text="👁️ Preview", 
                                       bg="#3498db", fg="white", font=("Helvetica", 10), 
                                       bd=0, padx=10,
                                       command=lambda path=original: show_preview_page(path))
        preview_btn_original.pack(side="right", padx=5)
        
        # Duplicate file
        duplicate_frame = tk.Frame(card_frame, bg="#ffffff")
        duplicate_frame.pack(fill="x", pady=5)
        
        checkbox_duplicate = tk.Checkbutton(duplicate_frame, text="Duplicate:", 
                                          variable=var_duplicate, bg="#ffffff", 
                                          fg="#2c3e50", font=("Helvetica", 11),
                                          command=lambda idx=i*2+1: handle_checkbox_selection(idx))
        checkbox_duplicate.pack(side="left", padx=(0, 10))
        
        duplicate_label = tk.Label(duplicate_frame, text=duplicate, font=("Helvetica", 11), 
                                 bg="#ffffff", fg="#7f8c8d", anchor="w", width=70)
        duplicate_label.pack(side="left", fill="x", expand=True)
        
        preview_btn_duplicate = tk.Button(duplicate_frame, text="👁️ Preview", 
                                        bg="#3498db", fg="white", font=("Helvetica", 10), 
                                        bd=0, padx=10,
                                        command=lambda path=duplicate: show_preview_page(path))
        preview_btn_duplicate.pack(side="right", padx=5)

    # Button frame at the bottom
    button_frame = tk.Frame(root, bg="#f0f2f5", padx=20, pady=20)
    button_frame.pack(fill="x")
    
    select_all_button = tk.Button(button_frame, text="✅ Select All", bg="#2ecc71", fg="white", 
                                font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=8,
                                command=lambda: [var.set(True) for var in check_vars])
    select_all_button.pack(side="left", padx=5)
    
    deselect_all_button = tk.Button(button_frame, text="❌ Deselect All", bg="#e74c3c", fg="white", 
                                  font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=8,
                                  command=lambda: [var.set(False) for var in check_vars])
    deselect_all_button.pack(side="left", padx=5)
    
    delete_button = tk.Button(button_frame, text="🗑️ Delete Selected", bg="#e74c3c", fg="white", 
                            font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=8,
                            command=delete_files)
    delete_button.pack(side="left", padx=5)
    
    move_button = tk.Button(button_frame, text="🚚 Move Selected", bg="#3498db", fg="white", 
                          font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=8,
                          command=move_files)
    move_button.pack(side="left", padx=5)
    
    back_button = tk.Button(button_frame, text="🔙 Back", bg="#95a5a6", fg="white", 
                          font=("Helvetica", 12, "bold"), bd=0, padx=15, pady=8,
                          command=browse_page)
    back_button.pack(side="right", padx=5)

# Function to browse and select a file or folder
def browse_path():
    global selected_path
    selected_path = filedialog.askopenfilename() if var.get() == 1 else filedialog.askdirectory()
    if selected_path:
        path_label.config(text=f"Selected: {selected_path}")

# Function to show browse page
def browse_page():
    clear_frame()

    # Background canvas with modern design
    canvas = tk.Canvas(root, bg="#f0f2f5", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    
    # Add decorative elements
    def draw_designs(event=None):
        canvas.delete("design")
        width = root.winfo_width()
        height = root.winfo_height()
        
        # Modern abstract shapes
        canvas.create_oval(width-200, -100, width+100, 300, fill="#e3f2fd", outline="", tags="design")
        canvas.create_oval(-100, height-200, 300, height+100, fill="#e8f5e9", outline="", tags="design")
        canvas.create_rectangle(width//2-150, height//2-150, width//2+150, height//2+150, 
                              fill="#fff3e0", outline="", tags="design", width=0)
        
        # Add some subtle lines
        for i in range(5):
            y = height//5 * (i+1)
            canvas.create_line(0, y, width, y, fill="#cfd8dc", width=1, tags="design")
    
    draw_designs()
    root.bind("<Configure>", draw_designs)

    # Main content frame
    content_frame = tk.Frame(canvas, bg="white", bd=0, relief="solid", 
                           highlightbackground="#cfd8dc", highlightthickness=1)
    content_frame.place(relx=0.5, rely=0.5, anchor="center", width=500, height=400)
 # Header
    header_frame = tk.Frame(content_frame, bg="#2c3e50", height=80)
    header_frame.pack(fill="x")
    
    title_label = tk.Label(header_frame, text="📁 File Duplicate Scanner", 
                          font=("Helvetica", 18, "bold"), fg="white", bg="#2c3e50")
    title_label.pack(pady=20)
    
    # Body
    body_frame = tk.Frame(content_frame, bg="white", padx=30, pady=30)
    body_frame.pack(fill="both", expand=True)
    
    # Selection type
    selection_frame = tk.Frame(body_frame, bg="white")
    selection_frame.pack(pady=(0, 20))
    
    global var
    var = tk.IntVar(value=1)  # 1 for file, 2 for folder
    
    file_radio = tk.Radiobutton(selection_frame, text="Select File", variable=var, value=1, 
                               bg="white", fg="#2c3e50", font=("Helvetica", 12), 
                               selectcolor="#f0f2f5", activebackground="white")
    file_radio.pack(side="left", padx=10)
    
    folder_radio = tk.Radiobutton(selection_frame, text="Select Folder", variable=var, value=2, 
                                 bg="white", fg="#2c3e50", font=("Helvetica", 12), 
                                 selectcolor="#f0f2f5", activebackground="white")
    folder_radio.pack(side="left", padx=10)
    
    # Browse button
    browse_button = tk.Button(body_frame, text="📂 Browse", bg="#3498db", fg="white", 
                            font=("Helvetica", 12, "bold"), bd=0, padx=20, pady=8,
                            command=browse_path)
    browse_button.pack(pady=10)
    
    # Selected path label
    global path_label
    path_label = tk.Label(body_frame, text="No file/folder selected", font=("Helvetica", 10), 
                         fg="#7f8c8d", bg="white", wraplength=400)
    path_label.pack(pady=10)
    
    # Scan button
    scan_button = tk.Button(body_frame, text="🔍 Scan for Duplicates", bg="#2ecc71", fg="white", 
                          font=("Helvetica", 12, "bold"), bd=0, padx=20, pady=8,
                          command=scan_duplicates)
    scan_button.pack(pady=20)

# Function to clear the frame
def clear_frame():
    for widget in root.winfo_children():
        widget.destroy()

# Function to validate email
def validate_email(email):
    return re.match(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$", email)

# Function to validate mobile number
def validate_mobile(mobile):
    return re.match(r"^[0-9]{10}$", mobile)

# Function to validate password
def validate_password(password):
    return len(password) >= 8

# Function to handle login
def handle_login():
    global current_user
    username = username_entry.get()
    password = password_entry.get()

    if not username or not password:
        messagebox.showwarning("Warning", "Please enter both username and password!")
        return

    # Check if user exists in local storage
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as file:
                for line in file:
                    if ":" not in line:
                        continue
                    stored_username, stored_password = line.strip().split(":", 1)
                    if username == stored_username and password == stored_password:
                        current_user = username
                        messagebox.showinfo("Success", "Login successful! 🎊")
                        browse_page()
                        return
        except PermissionError:
            messagebox.showerror("Error", "Cannot read user database. Check file permissions.")
            return
        except OSError as exc:
            messagebox.showerror("Error", f"Failed to read user database: {exc}")
            return
    
    # If user not found, redirect to signup page
    messagebox.showinfo("Info", "User not found. Redirecting to Signup Page...")
    show_signup_page()

# Function to handle signup
def handle_signup():
    global current_user
    email = email_entry.get()
    username = signup_username_entry.get()
    password = signup_password_entry.get()
    mobile = mobile_entry.get()

    if not email or not username or not password or not mobile:
        messagebox.showwarning("Warning", "Please fill all fields!")
        return

    # Validate email
    if not validate_email(email):
        messagebox.showwarning("Warning", "Invalid email address!")
        return

    # Validate password
    if not validate_password(password):
        messagebox.showwarning("Warning", "Password must be at least 8 characters long!")
        return

    # Validate mobile number
    if not validate_mobile(mobile):
        messagebox.showwarning("Warning", "Invalid mobile number!")
        return

    # Check if username already exists
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as file:
                for line in file:
                    if ":" not in line:
                        continue
                    stored_username, _ = line.strip().split(":", 1)
                    if username == stored_username:
                        messagebox.showwarning("Warning", "Username already exists!")
                        return
        except PermissionError:
            messagebox.showerror("Error", "Cannot access user database. Check file permissions.")
            return
        except OSError as exc:
            messagebox.showerror("Error", f"Failed to read user database: {exc}")
            return

    # Store user details locally
    try:
        with open(USERS_FILE, "a", encoding="utf-8") as file:
            file.write(f"{username}:{password}\n")

        # Store additional user info
        with open(USER_INFO_FILE, "a", encoding="utf-8") as file:
            file.write(f"{username}:{email}:{mobile}\n")
    except PermissionError:
        messagebox.showerror("Error", "Cannot write user data. Try running from a writable folder.")
        return
    except OSError as exc:
        messagebox.showerror("Error", f"Failed to store user data: {exc}")
        return

    current_user = username
    messagebox.showinfo("Success", "Signup successful! 🎉")
    browse_page()

# Function to show login page
def show_login_page():
    clear_frame()

    # Background canvas with modern design
    canvas = tk.Canvas(root, bg="#f0f2f5", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    
    # Add decorative elements
    def draw_designs(event=None):
        canvas.delete("design")
        width = root.winfo_width()
        height = root.winfo_height()
        
        # Modern abstract shapes
        canvas.create_oval(width-200, -100, width+100, 300, fill="#e3f2fd", outline="", tags="design")
        canvas.create_oval(-100, height-200, 300, height+100, fill="#e8f5e9", outline="", tags="design")
        canvas.create_rectangle(width//2-150, height//2-150, width//2+150, height//2+150, 
                              fill="#fff3e0", outline="", tags="design", width=0)
        
        # Add some subtle lines
        for i in range(5):
            y = height//5 * (i+1)
            canvas.create_line(0, y, width, y, fill="#cfd8dc", width=1, tags="design")
    
    draw_designs()
    root.bind("<Configure>", draw_designs)

    # Main content frame
    content_frame = tk.Frame(canvas, bg="white", bd=0, relief="solid", 
                           highlightbackground="#cfd8dc", highlightthickness=1)
    content_frame.place(relx=0.5, rely=0.5, anchor="center", width=400, height=450)
    
    # Header
    header_frame = tk.Frame(content_frame, bg="#2c3e50", height=80)
    header_frame.pack(fill="x")
    
    title_label = tk.Label(header_frame, text="🔐 Login", font=("Helvetica", 18, "bold"), 
                          fg="white", bg="#2c3e50")
    title_label.pack(pady=20)
    
    # Body
    body_frame = tk.Frame(content_frame, bg="white", padx=30, pady=30)
    body_frame.pack(fill="both", expand=True)
    
    # Username field
    username_label = tk.Label(body_frame, text="Username:", font=("Helvetica", 11), 
                            fg="#2c3e50", bg="white", anchor="w")
    username_label.pack(fill="x", pady=(0, 5))
    
    global username_entry
    username_entry = tk.Entry(body_frame, font=("Helvetica", 12), bg="#f5f5f5", 
                            fg="#333", bd=1, relief="solid", highlightthickness=0)
    username_entry.pack(fill="x", pady=(0, 15))
    
    # Password field
    password_label = tk.Label(body_frame, text="Password:", font=("Helvetica", 11), 
                            fg="#2c3e50", bg="white", anchor="w")
    password_label.pack(fill="x", pady=(0, 5))
    
    global password_entry
    password_entry = tk.Entry(body_frame, show="*", font=("Helvetica", 12), bg="#f5f5f5", 
                            fg="#333", bd=1, relief="solid", highlightthickness=0)
    password_entry.pack(fill="x", pady=(0, 20))
    
    # Login button
    login_button = tk.Button(body_frame, text="Login", bg="#2ecc71", fg="white", 
                           font=("Helvetica", 12, "bold"), bd=0, padx=20, pady=8,
                           command=handle_login)
    login_button.pack(fill="x", pady=(10, 20))
    
    # Signup link
    signup_link = tk.Label(body_frame, text="Don't have an account? Sign up here", 
                         fg="#3498db", cursor="hand2", bg="white", font=("Helvetica", 10))
    signup_link.pack(pady=10)
    signup_link.bind("<Button-1>", lambda e: show_signup_page())

# Function to show signup page
def show_signup_page():
    clear_frame()

    # Background canvas with modern design
    canvas = tk.Canvas(root, bg="#f0f2f5", highlightthickness=0)
    canvas.pack(fill="both", expand=True)
    
    # Add decorative elements
    def draw_designs(event=None):
        canvas.delete("design")
        width = root.winfo_width()
        height = root.winfo_height()
        
        # Modern abstract shapes
        canvas.create_oval(width-200, -100, width+100, 300, fill="#e3f2fd", outline="", tags="design")
        canvas.create_oval(-100, height-200, 300, height+100, fill="#e8f5e9", outline="", tags="design")
        canvas.create_rectangle(width//2-150, height//2-150, width//2+150, height//2+150, 
                              fill="#fff3e0", outline="", tags="design", width=0)
        
        # Add some subtle lines
        for i in range(5):
            y = height//5 * (i+1)
            canvas.create_line(0, y, width, y, fill="#cfd8dc", width=1, tags="design")
    
    draw_designs()
    root.bind("<Configure>", draw_designs)

    # Main content frame
    content_frame = tk.Frame(canvas, bg="white", bd=0, relief="solid", 
                           highlightbackground="#cfd8dc", highlightthickness=1)
    content_frame.place(relx=0.5, rely=0.5, anchor="center", width=450, height=550)
    
    # Header
    header_frame = tk.Frame(content_frame, bg="#2c3e50", height=80)
    header_frame.pack(fill="x")
    title_label = tk.Label(header_frame, text="🔐 Sign Up", font=("Helvetica", 18, "bold"), 
                          fg="white", bg="#2c3e50")
    title_label.pack(pady=20)
    
    # Body
    body_frame = tk.Frame(content_frame, bg="white", padx=30, pady=30)
    body_frame.pack(fill="both", expand=True)
    
    # Email field
    email_label = tk.Label(body_frame, text="Email:", font=("Helvetica", 11), 
                         fg="#2c3e50", bg="white", anchor="w")
    email_label.pack(fill="x", pady=(0, 5))
    
    global email_entry
    email_entry = tk.Entry(body_frame, font=("Helvetica", 12), bg="#f5f5f5", 
                         fg="#333", bd=1, relief="solid", highlightthickness=0)
    email_entry.pack(fill="x", pady=(0, 15))
    
    # Username field
    signup_username_label = tk.Label(body_frame, text="Username:", font=("Helvetica", 11), 
                                   fg="#2c3e50", bg="white", anchor="w")
    signup_username_label.pack(fill="x", pady=(0, 5))
    
    global signup_username_entry
    signup_username_entry = tk.Entry(body_frame, font=("Helvetica", 12), bg="#f5f5f5", 
                                   fg="#333", bd=1, relief="solid", highlightthickness=0)
    signup_username_entry.pack(fill="x", pady=(0, 15))
    
    # Password field
    signup_password_label = tk.Label(body_frame, text="Password (min 8 characters):", 
                                   font=("Helvetica", 11), fg="#2c3e50", bg="white", anchor="w")
    signup_password_label.pack(fill="x", pady=(0, 5))
    
    global signup_password_entry
    signup_password_entry = tk.Entry(body_frame, show="*", font=("Helvetica", 12), 
                                   bg="#f5f5f5", fg="#333", bd=1, relief="solid", 
                                   highlightthickness=0)
    signup_password_entry.pack(fill="x", pady=(0, 15))
    
    # Mobile field
    mobile_label = tk.Label(body_frame, text="Mobile Number:", font=("Helvetica", 11), 
                          fg="#2c3e50", bg="white", anchor="w")
    mobile_label.pack(fill="x", pady=(0, 5))
    
    global mobile_entry
    mobile_entry = tk.Entry(body_frame, font=("Helvetica", 12), bg="#f5f5f5", 
                          fg="#333", bd=1, relief="solid", highlightthickness=0)
    mobile_entry.pack(fill="x", pady=(0, 20))
    
    # Signup button
    signup_button = tk.Button(body_frame, text="Sign Up", bg="#2ecc71", fg="white", 
                            font=("Helvetica", 12, "bold"), bd=0, padx=20, pady=8,
                            command=handle_signup)
    signup_button.pack(fill="x", pady=(10, 20))
    
    # Login link
    login_link = tk.Label(body_frame, text="Already have an account? Login here", 
                        fg="#3498db", cursor="hand2", bg="white", font=("Helvetica", 10))
    login_link.pack(pady=10)
    login_link.bind("<Button-1>", lambda e: show_login_page())

# Main application
root = tk.Tk()
root.title("File Duplicate Scanner")
root.geometry("800x600")
root.configure(bg="#f0f2f5")

# Set minimum window size
root.minsize(800, 600)

# Center the window on screen
window_width = root.winfo_reqwidth()
window_height = root.winfo_reqheight()
position_right = int(root.winfo_screenwidth()/2 - window_width/2)
position_down = int(root.winfo_screenheight()/2 - window_height/2)
root.geometry(f"+{position_right}+{position_down}")

# Show login page initially
show_login_page()

root.mainloop()