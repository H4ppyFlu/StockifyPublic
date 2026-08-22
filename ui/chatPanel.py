import threading
import tkinter as tk

from domain import chatAssistant


class ChatPanel:
    """Optional Claude-powered chat panel, gridded into column 2 of
    root. Fully self-contained: StockifyApp constructs it and never
    calls back into it afterward.
    """

    def __init__(self, root: tk.Tk, column: int) -> None:
        self._root = root
        self._column = column
        self._chatHistory: list[dict[str, str]] = []
        self._buildChatPanel()

    def _buildChatPanel(self) -> None:
        frame = tk.Frame(self._root, padx=6, pady=6)
        frame.grid(row=0, column=self._column, sticky='nsew')
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        self._chatText = tk.Text(
            frame, width=42, state='disabled', wrap='word'
        )
        self._chatText.grid(row=0, column=0, sticky='nsew')
        scrollbar = tk.Scrollbar(frame, command=self._chatText.yview)
        scrollbar.grid(row=0, column=1, sticky='ns')
        self._chatText.config(yscrollcommand=scrollbar.set)

        entryRow = tk.Frame(frame)
        entryRow.grid(
            row=1, column=0, columnspan=2, sticky='ew', pady=(6, 0)
        )
        entryRow.columnconfigure(0, weight=1)
        self._chatEntry = tk.Entry(entryRow)
        self._chatEntry.grid(row=0, column=0, sticky='ew')
        self._chatEntry.bind('<Return>', lambda _: self._onChatSend())
        self._btnChatSend = tk.Button(
            entryRow, text='Send', command=self._onChatSend
        )
        self._btnChatSend.grid(row=0, column=1, padx=(4, 0))

        tk.Button(
            frame, text='Clear', command=self._onChatClear
        ).grid(row=2, column=0, columnspan=2, sticky='ew', pady=(4, 0))

        if not chatAssistant.isAvailable():
            self._chatEntry.config(state='disabled')
            self._btnChatSend.config(state='disabled')
            self._appendChatLine(
                'Set ANTHROPIC_API_KEY to enable chat.'
            )

    def _appendChatLine(self, text: str) -> None:
        self._chatText.config(state='normal')
        self._chatText.insert('end', text + '\n\n')
        self._chatText.see('end')
        self._chatText.config(state='disabled')

    def _onChatSend(self) -> None:
        userText = self._chatEntry.get().strip()
        if not userText:
            return
        self._chatEntry.delete(0, 'end')
        self._appendChatLine(f'You: {userText}')
        self._btnChatSend.config(state='disabled')
        self._chatEntry.config(state='disabled')
        threading.Thread(
            target=self._chatThread, args=(userText,), daemon=True
        ).start()

    def _chatThread(self, userText: str) -> None:
        try:
            replyText, history = chatAssistant.sendMessage(
                self._chatHistory, userText
            )
            self._root.after(
                0, lambda: self._onChatDone(replyText, history, None)
            )
        except chatAssistant.ChatError as e:
            self._root.after(
                0, lambda err=e: self._onChatDone(None, None, err)
            )

    def _onChatDone(
        self,
        replyText: str | None,
        history: list[dict[str, str]] | None,
        err: chatAssistant.ChatError | None,
    ) -> None:
        self._btnChatSend.config(state='normal')
        self._chatEntry.config(state='normal')
        if err:
            self._appendChatLine(f'Error: {err}')
        else:
            self._chatHistory = history
            self._appendChatLine(f'Claude: {replyText}')

    def _onChatClear(self) -> None:
        self._chatHistory = []
        self._chatText.config(state='normal')
        self._chatText.delete('1.0', 'end')
        self._chatText.config(state='disabled')
