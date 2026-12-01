/** @odoo-module ignore **/
/*
 * Openbiblica website behaviour (Odoo 20 port).
 *
 * Replaces the Odoo 14 files website_openbiblica.js and transliterate.js, which used
 * odoo.define / web.ajax / jQuery / summernote (all gone from the modern frontend).
 * This is a plain script on purpose: it only talks to the module's own JSON-RPC routes
 * through fetch(), so it does not depend on Odoo's internal JS API.
 */
(function () {
    "use strict";

    // ------------------------------------------------------------------
    // helpers
    // ------------------------------------------------------------------
    let rpcId = 0;

    async function rpc(url, params) {
        const response = await fetch(url, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "same-origin",
            body: JSON.stringify({ jsonrpc: "2.0", method: "call", params: params || {}, id: ++rpcId }),
        });
        const payload = await response.json();
        if (payload.error) {
            const message = (payload.error.data && payload.error.data.message) || payload.error.message;
            throw new Error(message || "Server error");
        }
        return payload.result;
    }

    function qs(root, selector) {
        return root.querySelector(selector);
    }

    function qsa(root, selector) {
        return Array.from(root.querySelectorAll(selector));
    }

    function setVisible(el, visible) {
        if (!el) {
            return;
        }
        el.classList.toggle("d-none", !visible);
        el.style.display = visible ? "" : "none";
    }

    /** The element to hide/show for a select: the select itself in inline forms, else its wrapper. */
    function box(select) {
        if (!select) {
            return null;
        }
        const parent = select.parentElement;
        return parent && parent.tagName !== "FORM" ? parent : select;
    }

    /** Remove every option but the first (the placeholder). */
    function resetSelect(select) {
        if (!select) {
            return;
        }
        while (select.options.length > 1) {
            select.remove(1);
        }
    }

    function fillSelect(select, items) {
        if (!select) {
            return 0;
        }
        resetSelect(select);
        (items || []).forEach((item) => select.add(new Option(item.name, item.id)));
        return (items || []).length;
    }

    /** Load ``url`` into ``select`` and show it only when it has entries. */
    async function loadInto(select, url, params) {
        if (!select) {
            return;
        }
        try {
            const count = fillSelect(select, await rpc(url, params));
            setVisible(box(select), count > 0);
        } catch (error) {
            console.error("Openbiblica:", url, error);
        }
    }

    function hideSelects(selects) {
        selects.forEach((select) => {
            resetSelect(select);
            setVisible(box(select), false);
        });
    }

    function onChange(select, handler) {
        if (select) {
            select.addEventListener("change", handler);
        }
    }

    function val(root, name) {
        const el = qs(root, `[name='${name}']`);
        return el ? el.value : "";
    }

    function submitForm(form) {
        if (form) {
            form.submit();
        }
    }

    // ------------------------------------------------------------------
    // search bars
    // ------------------------------------------------------------------
    function initBibleSearch(form) {
        const lang = qs(form, "select[name='langu_id']");
        const bible = qs(form, "select[name='bib_id']");
        const book = qs(form, "select[name='boo_id']");
        const chapter = qs(form, "select[name='chap_id']");
        const verse = qs(form, "select[name='ver_id']");

        hideSelects([bible, book, chapter, verse]);
        rpc("/get/langs", {}).then((langs) => fillSelect(lang, langs)).catch(console.error);

        onChange(lang, () => {
            hideSelects([bible, book, chapter, verse]);
            if (lang.value) {
                loadInto(bible, "/get/bibles", { lang_id: lang.value });
            }
        });
        onChange(bible, () => {
            hideSelects([book, chapter, verse]);
            if (bible.value) {
                loadInto(book, "/get/book", { bible_id: bible.value });
            }
        });
        onChange(book, () => {
            hideSelects([chapter, verse]);
            if (book.value) {
                loadInto(chapter, "/get/chapter", { book_id: book.value });
            }
        });
        onChange(chapter, () => {
            hideSelects([verse]);
            if (chapter.value) {
                loadInto(verse, "/get/verse", { chapter_id: chapter.value });
            }
        });
    }

    function initDictionarySearch(form) {
        const sourceLang = qs(form, "select[name='dict_s_lang_id']");
        const targetLang = qs(form, "select[name='dict_t_lang_id']");
        const dictionary = qs(form, "select[name='dicti_id']");

        hideSelects([targetLang, dictionary]);
        rpc("/get/source_langs", {}).then((langs) => fillSelect(sourceLang, langs)).catch(console.error);

        onChange(sourceLang, () => {
            hideSelects([targetLang, dictionary]);
            if (sourceLang.value) {
                loadInto(targetLang, "/get/target_langs", { source_lang_id: sourceLang.value });
            }
        });
        onChange(targetLang, () => {
            hideSelects([dictionary]);
            if (targetLang.value) {
                loadInto(dictionary, "/get/dictionaries", {
                    source_lang_id: sourceLang.value,
                    target_lang_id: targetLang.value,
                });
            }
        });
    }

    // ------------------------------------------------------------------
    // source / dictionary pickers
    // ------------------------------------------------------------------
    function initAddBookSource(root) {
        const langSource = qs(root, "select[name='source_lang_id']");
        const bibleSource = qs(root, "select[name='source_bible_id']");
        const bookSource = qs(root, "select[name='source_book_id']");
        const langTarget = qs(root, "select[name='target_lang_id']");
        const dictionary = qs(root, "select[name='dictionary_id']");
        const submit = qs(root, "div[name='submit']");

        hideSelects([bibleSource, bookSource, langTarget, dictionary]);
        setVisible(submit, false);
        rpc("/get/langs", {}).then((langs) => fillSelect(langSource, langs)).catch(console.error);

        onChange(langSource, () => {
            hideSelects([bibleSource, bookSource, langTarget, dictionary]);
            setVisible(submit, false);
            if (langSource.value) {
                loadInto(bibleSource, "/get/bibles", { lang_id: langSource.value });
            }
        });
        onChange(bibleSource, () => {
            hideSelects([bookSource, langTarget, dictionary]);
            setVisible(submit, false);
            if (bibleSource.value) {
                loadInto(bookSource, "/get/book", { bible_id: bibleSource.value });
            }
        });
        onChange(bookSource, () => {
            hideSelects([langTarget, dictionary]);
            setVisible(submit, Boolean(bookSource.value));
            if (bookSource.value) {
                loadInto(langTarget, "/get/target_langs", { source_lang_id: langSource.value });
            }
        });
        onChange(langTarget, () => {
            hideSelects([dictionary]);
            if (langTarget.value) {
                loadInto(dictionary, "/get/dictionaries", {
                    source_lang_id: langSource.value,
                    target_lang_id: langTarget.value,
                });
            }
        });
    }

    function initAddBibleSource(root) {
        const langSource = qs(root, "select[name='lang']");
        const bibleSource = qs(root, "select[name='bible']");
        const submit = qs(root, "div[name='submit']");

        hideSelects([bibleSource]);
        setVisible(submit, false);
        rpc("/get/langs", {}).then((langs) => fillSelect(langSource, langs)).catch(console.error);

        onChange(langSource, () => {
            hideSelects([bibleSource]);
            setVisible(submit, false);
            if (langSource.value) {
                loadInto(bibleSource, "/get/bibles", { lang_id: langSource.value });
            }
        });
        onChange(bibleSource, () => setVisible(submit, Boolean(bibleSource.value)));
    }

    /** Target language -> dictionary pickers (bible default dictionary and book dictionary). */
    function initDictionaryPicker(form, dictionaryFieldName) {
        const sourceLang = val(form, "source_lang_id");
        const targetLang = qs(form, "select[name='target_lang_id']");
        const dictionary = qs(form, `select[name='${dictionaryFieldName}']`);

        hideSelects([dictionary]);
        loadInto(targetLang, "/get/target_langs", { source_lang_id: sourceLang });
        onChange(targetLang, () => {
            hideSelects([dictionary]);
            if (targetLang.value) {
                loadInto(dictionary, "/get/dictionaries", {
                    source_lang_id: sourceLang,
                    target_lang_id: targetLang.value,
                });
            }
        });
    }

    function initDefaultBible(form) {
        const select = qs(form, "select[name='biblica_id']");
        rpc("/get/bibles", { lang_id: val(form, "source_lang_id") })
            .then((bibles) => fillSelect(select, bibles))
            .catch(console.error);
    }

    function initDictReference(form) {
        const select = qs(form, "select[name='dict_reference_id']");
        rpc("/get/dict_ref", { dict_lang_id: val(form, "dict_lang_id") })
            .then((dicts) => fillSelect(select, dicts))
            .catch(console.error);
    }

    // ------------------------------------------------------------------
    // long running jobs, processed chapter by chapter
    // ------------------------------------------------------------------
    function report(root, text) {
        const el = qs(root, "#report");
        if (el) {
            el.textContent = text;
        }
    }

    function redirectFromResult(data, fallback) {
        if (data && data.bible_id) {
            window.location = "/bible/" + data.bible_id;
        } else if (data && data.book_id) {
            window.location = "/book/" + data.book_id;
        } else {
            window.location = fallback;
        }
    }

    function setVal(root, name, value) {
        const el = qs(root, `input[name='${name}']`);
        if (el) {
            el.value = value === undefined || value === null || value === false ? "" : value;
        }
    }

    /** sourcing / copying / removing a source: loop on s_chapter_id. */
    function runSourceLoop(root, url) {
        const step = async () => {
            try {
                const data = await rpc(url, {
                    bible_id: val(root, "bible_id"),
                    book_id: val(root, "book_id"),
                    s_chapter_id: val(root, "s_chapter_id"),
                });
                if (data && data.s_chapter_id) {
                    report(root, data.s_chapter_id);
                    setVal(root, "bible_id", data.bible_id);
                    setVal(root, "book_id", data.book_id);
                    setVal(root, "s_chapter_id", data.s_chapter_id);
                    step();
                } else {
                    redirectFromResult(data, "/");
                }
            } catch (error) {
                report(root, error.message);
            }
        };
        step();
    }

    /** removing a bible/book: loop on chapter_id. */
    function runRemoveLoop(root) {
        const step = async () => {
            try {
                const data = await rpc("/remove/p/", {
                    bible_id: val(root, "bible_id"),
                    chapter_id: val(root, "chapter_id"),
                });
                if (data && data.chapter_id) {
                    report(root, data.chapter_id);
                    setVal(root, "bible_id", data.bible_id);
                    setVal(root, "chapter_id", data.chapter_id);
                    step();
                } else if (data && data.bible_id) {
                    window.location = "/bible/" + data.bible_id;
                } else {
                    window.location = "/my/openbiblica";
                }
            } catch (error) {
                report(root, error.message);
            }
        };
        step();
    }

    /** cleaning a book before re-installing its USFM file. */
    function runCleaningLoop(root) {
        const step = async () => {
            try {
                const data = await rpc("/cleaning/p/", { chapter_id: val(root, "chapter_id") });
                if (data && data.chapter_id) {
                    report(root, data.chapter_id);
                    setVal(root, "chapter_id", data.chapter_id);
                    step();
                } else {
                    submitForm(qs(root, "form#install_next"));
                }
            } catch (error) {
                report(root, error.message);
            }
        };
        step();
    }

    function runWordMapping(root) {
        const step = async () => {
            try {
                const data = await rpc("/wordmappingjs", { tot: val(root, "total") });
                if (data && data.total_mapped) {
                    const counter = qs(root, "span[name='total']");
                    if (counter) {
                        counter.textContent = data.total_mapped;
                    }
                    setVal(root, "total", data.total_mapped);
                    step();
                } else {
                    window.location = "/";
                }
            } catch (error) {
                console.error("Openbiblica word mapping:", error);
            }
        };
        step();
    }

    // ------------------------------------------------------------------
    // edit mode / source toggles
    // ------------------------------------------------------------------
    function setEditMode(editing) {
        qsa(document, "a[name='switch_show']").forEach((a) => setVisible(a.parentElement, !editing));
        qsa(document, "a[name='switch_hide']").forEach((a) => setVisible(a.parentElement, editing));
        qsa(document, "[name='show_items']").forEach((el) => setVisible(el, editing));
        qsa(document, "[name='hide_items']").forEach((el) => setVisible(el, !editing));
    }

    function setSourceVisible(visible) {
        qsa(document, "a[name='show_source']").forEach((a) => setVisible(a.parentElement, !visible));
        qsa(document, "a[name='hide_source']").forEach((a) => setVisible(a.parentElement, visible));
        qsa(document, "[name='source_item']").forEach((el) => setVisible(el, visible));
    }

    function onDocumentClick(ev) {
        const confirmLink = ev.target.closest("[data-ob-confirm]");
        if (confirmLink && !window.confirm(confirmLink.dataset.obConfirm)) {
            ev.preventDefault();
            return;
        }
        const link = ev.target.closest("a[name]");
        if (!link) {
            return;
        }
        const actions = {
            switch_show: () => setEditMode(true),
            switch_hide: () => setEditMode(false),
            show_source: () => setSourceVisible(true),
            hide_source: () => setSourceVisible(false),
        };
        const action = actions[link.getAttribute("name")];
        if (action) {
            ev.preventDefault();
            action();
        }
    }

    // ------------------------------------------------------------------
    // boot
    // ------------------------------------------------------------------
    function start() {
        if (!document.querySelector(".o_openbiblica")) {
            return; // not an Openbiblica page
        }
        document.addEventListener("click", onDocumentClick);

        qsa(document, "form.o_bible_search").forEach(initBibleSearch);
        qsa(document, "form.o_dictionary_search").forEach(initDictionarySearch);

        if (document.querySelector(".o_source_menu")) {
            setVisible(document.getElementById("source_menu"), true);
        }
        if (document.querySelector(".o_edit_mode")) {
            setVisible(document.getElementById("editor_menu"), true);
        }

        // auto-submit the source / language selectors
        qsa(document, "form.o_select_source").forEach((form) => {
            qsa(form, "select[name='select_source'], select[name='select_lang']").forEach((select) =>
                select.addEventListener("change", () => submitForm(form))
            );
        });

        qsa(document, ".o_add_book_source").forEach(initAddBookSource);
        qsa(document, ".o_add_bible_source").forEach(initAddBibleSource);
        qsa(document, "form.o_select_dictionary").forEach((form) => initDictionaryPicker(form, "dictionary_id"));
        qsa(document, "form.o_select_book_dictionary").forEach((form) => initDictionaryPicker(form, "dictio_id"));
        qsa(document, "form.o_default_bible").forEach(initDefaultBible);
        qsa(document, "form.o_dict_reference").forEach(initDictReference);

        // multi-step jobs
        // USFM import / export pages post themselves to process the next chapter
        qsa(document, ".o_install_next").forEach((root) => submitForm(qs(root, "form")));
        qsa(document, ".o_sourcing_b").forEach((root) => runSourceLoop(root, "/submit/sourcing/"));
        qsa(document, ".o_copying_b").forEach((root) => runSourceLoop(root, "/copying/source/"));
        qsa(document, ".o_remove_source").forEach((root) => runSourceLoop(root, "/remove/source/"));
        qsa(document, ".o_remove").forEach(runRemoveLoop);
        qsa(document, ".o_cleaning").forEach(runCleaningLoop);
        qsa(document, ".o_wordmapping").forEach((root) => {
            if (qs(root, "input[name='total']")) {
                runWordMapping(root);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", start);
    } else {
        start();
    }
})();
