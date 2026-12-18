import { LightningElement, api } from 'lwc';
import generate from '@salesforce/apex/MyLLMController.generate';

export default class MyLlmChat extends LightningElement {
    @api cardTitle = 'My LLM';
    @api maxNewTokens = 200;

    prompt = '';
    temperature = 0.8;
    messages = [];
    isLoading = false;
    nextId = 0;

    get isEmpty() {
        return this.messages.length === 0 && !this.isLoading;
    }

    get isSendDisabled() {
        return this.isLoading || !this.prompt || !this.prompt.trim();
    }

    handlePromptChange(event) {
        this.prompt = event.detail.value;
    }

    handleTemperatureChange(event) {
        this.temperature = event.detail.value;
    }

    handleKeyDown(event) {
        // Enter sends, Shift+Enter adds a new line.
        if (event.key === 'Enter' && !event.shiftKey) {
            event.preventDefault();
            this.prompt = event.target.value;
            this.handleSend();
        }
    }

    async handleSend() {
        if (this.isSendDisabled) {
            return;
        }
        const text = this.prompt;
        this.prompt = '';
        this.addMessage('You', text, false);
        this.isLoading = true;
        try {
            const completion = await generate({
                prompt: text,
                maxNewTokens: this.maxNewTokens,
                temperature: this.temperature
            });
            this.addMessage('My LLM', completion || '(no text returned)', false);
        } catch (error) {
            const message = (error && error.body && error.body.message) || 'Something went wrong.';
            this.addMessage('Error', message, true);
        } finally {
            this.isLoading = false;
        }
    }

    addMessage(author, text, isError) {
        const fromUser = author === 'You';
        let cssClass = 'bubble slds-p-around_x-small slds-m-bottom_x-small';
        if (fromUser) {
            cssClass += ' bubble-user';
        } else if (isError) {
            cssClass += ' bubble-error';
        } else {
            cssClass += ' bubble-model';
        }
        this.messages = [...this.messages, { id: this.nextId++, author, text, cssClass }];
        // Scroll to the newest message after render.
        // eslint-disable-next-line @lwc/lwc/no-async-operation
        requestAnimationFrame(() => {
            const log = this.refs.log;
            if (log) {
                log.scrollTop = log.scrollHeight;
            }
        });
    }
}
