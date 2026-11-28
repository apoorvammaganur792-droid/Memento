const TODO_API = "memento.memento.page.to_do.to_do";

frappe.pages["to-do"].on_page_load = function (wrapper) {
	wrapper.todo = new Todo(wrapper);
};

frappe.pages["to-do"].on_page_show = function (wrapper) {
	wrapper.todo && wrapper.todo.refresh();
};

class Todo{
	constructor(wrapper) {
		this.page = frappe.ui.make_app_page({
			parent: wrapper,
			title: __("Todo"),
			single_column: true,
		});
		this.items = [];
		this.filter = "All";
        this.task_id = "TSK-24-10-2026-30"
        this.doctype ="Tasks"
		this.make();
        this.make_filter();
	}

	make() {
		this.$wrap = $(`
			<div class="tc-wrap">
				<div class="tc-list"></div>
				<div class="tc-input">
					<textarea class="form-control" rows="1"
						placeholder="${__("Add a todo... (Enter to add, Shift+Enter for new line)")}"></textarea>
					<button class="btn btn-primary btn-sm tc-add">${__("ToDo")}</button>
				</div>
			</div>
		`).appendTo(this.page.main);

		this.$list = this.$wrap.find(".tc-list");
		this.$input = this.$wrap.find("textarea");

		this.$wrap.find(".tc-add").on("click", () => this.add());
		this.$input.on("keydown", (e) => {
			if (e.key === "Enter" && !e.shiftKey) {
				e.preventDefault();
				this.add();
			}
		});
		this.$input.on("input", (e) => {
			e.target.style.height = "auto";
			e.target.style.height = Math.min(e.target.scrollHeight, 140) + "px";
		});

		this.$list.on("change", ".tc-check", (e) => {
			const name = $(e.currentTarget).closest(".tc-item").data("name");
			this.toggle(name, e.currentTarget.checked);
		});
		this.$list.on("click", ".tc-del", (e) => {
			const name = $(e.currentTarget).closest(".tc-item").data("name");
			frappe.confirm(__("Delete this todo?"), () => this.remove(name));
		});

        this.$list.on("click", ".tc-edit", (e) => {
            const $item = $(e.currentTarget).closest(".tc-item");
            this.start_edit($item.data("name"), $item);
        });
	}

    // make_filter() {
    //     this.page.show_actions_menu();
    //     ["All", "Open", "Done"].forEach((f) => {
    //         this.page.add_actions_menu_item(__(f), () => this.set_filter(f), true);
    //     });
    // }

    make_filter() {
        this.filter = "All";
        const field = this.page.add_field({
            fieldname: "filter",
            label: __("Show"),
            fieldtype: "Select",
            options: ["All", "Open", "Done"],
            default: "All",
            change: () => {
                this.filter = field.get_value() || "All";
                this.render();
            },
        });
        this.filter_field = field;

        // move it next to the top-right buttons, and hide the now-empty filter bar
        $(field.wrapper).addClass("tc-filter-field").prependTo(this.page.page_actions);
        this.page.page_form.hide();
    }

    set_filter(value) {
        this.filter = value;
        this.items && this.render();
    }

    

	resolve_ref() {
		// /app/todo-comments            -> your own list (on your User record)
		// /app/todo-comments/Project/P1 -> list on any document
		const route = frappe.get_route();
		const mine = route.length < 3;
		this.ref = mine
			? { dt: "User", dn: frappe.session.user }
			: { dt: route[1], dn: route[2] };
		this.page.set_title(mine ? __("My ToDo") : `${__("Todos")}: ${this.ref.dn}`);
        // this.task_id = "TSK-24-10-2026-30"
        // this.doctype ="Tasks" 

	}

	refresh() {
		this.resolve_ref();
		const key = `${this.ref.dt}/${this.ref.dn}`;
		// on_page_show can fire right after on_page_load; skip the duplicate fetch
		if (key === this._key && Date.now() - this._at < 500) return;
		this._key = key;
		this._at = Date.now();
		this.load();
	}

	load() {
		return frappe.call({
				method: `${TODO_API}.get_todos`,
				args: { task_id: this.task_id, doctype: this.doctype },
			})
			.then((r) => {
				this.items = r.message || [];
				this.render(true);
			});
	}

	render(scroll_bottom) {
		const list = this.$list[0];
		const prev = list.scrollTop;
		const show = (i) =>
			this.filter === "All" || (this.filter === "Done" ? i.todo_done : !i.todo_done);
		const rows = this.items.filter(show);

		this.$list.empty();
		if (!rows.length) {
			this.$list.append(`<div class="tc-empty text-muted">${__("Nothing here yet")}</div>`);
		}
		rows.forEach((r) => this.$list.append(this.row_html(r)));

		const done = this.items.filter((i) => i.todo_done).length;
		if (this.items.length) {
			this.page.set_indicator(
				`${done}/${this.items.length} ${__("done")}`,
				done === this.items.length ? "green" : "orange"
			);
		} else {
			this.page.clear_indicator();
		}

		list.scrollTop = scroll_bottom ? list.scrollHeight : prev;
	}

	row_html(r) {
		const text = frappe.utils.escape_html(r.text).replace(/\n/g, "<br>");
		const done_on = r.todo_done && r.todo_done_on
			? ` · ${__("done")} ${frappe.datetime.comment_when(r.todo_done_on)}`
			: "";
		return `
			<div class="tc-item ${r.todo_done ? "done" : ""}" data-name="${r.name}">
				<input type="checkbox" class="tc-check" ${r.todo_done ? "checked" : ""}>
				<div class="tc-body">
					<div class="tc-text">${text}</div>
					<div class="tc-meta">
						${frappe.utils.escape_html(r.full_name)} · ${frappe.datetime.comment_when(r.creation)}${done_on}
					</div>
				</div>
                <div class="tc-actions">
                    <button class="btn btn-xs btn-link tc-del" title="${__("Delete")}">&times;</button>
                    <button class="btn btn-xs btn-link tc-edit" title="${__("Edit")}">
                        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor"
                            stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                            <path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4Z"/>
                        </svg>
                    </button>
                </div>
			</div>`;
	}

	add() {
		const text = this.$input.val().trim();
		if (!text) return;
		this.$input.val("").trigger("input");
		frappe
			.call({
				method: `${TODO_API}.add_todo`,
				args: {
                    doctype: this.doctype,
					task_id: this.task_id,
					todo:   text
				},
			})
			.then((r) => {
				this.items.push(r.message);
				if (this.filter === "Done") {
					this.page.fields_dict.filter.set_value("All");
				}
                // if (this.filter !== "All") this.set_filter("All");
				this.render(true);
			});
	}

	toggle(name, checked) {
		const item = this.items.find((i) => i.name === name);
		if (!item) return;
		item.todo_done = checked ? 1 : 0;
		this.render();
		frappe
			.call({ method: `${TODO_API}.set_done`, args: { name, done: item.todo_done } })
			.then((r) => {
				Object.assign(item, r.message);
				this.render();
			})
			.catch(() => {
				item.todo_done = checked ? 0 : 1;
				this.render();
			});
	}


    start_edit(name, $item) {
        const item = this.items.find((i) => i.name === name);
        if (!item || $item.find(".tc-edit-box").length) return;

        const $box = $(`<textarea class="form-control tc-edit-box" rows="2"></textarea>`).val(item.text);
        $item.find(".tc-text").hide().after($box);
        $box.focus();

        let finished = false;
        const finish = (save) => {
            if (finished) return;
            finished = true;
            const text = $box.val().trim();
            if (save && text && text !== item.text) this.save_edit(item, text);
            else this.render();
        };

        $box.on("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                finish(true);
            } else if (e.key === "Escape") {
                finish(false);
            }
        });
        $box.on("blur", () => finish(true));
    }

    save_edit(item, text) {
        const old = item.text;
        item.text = text;
        this.render();
        frappe
            .call({ method: `${TODO_API}.update_todo`, args: { name: item.name, todo: text } })
            .catch(() => {
                item.text = old;
                this.render();
            });
    }


	remove(name) {
		frappe.call({ method: `${TODO_API}.delete_todo`, args: { name } }).then(() => {
			this.items = this.items.filter((i) => i.name !== name);
			this.render();
		});
	}
}

