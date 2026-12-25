import dotenv
import os 
from openai import OpenAI
import tiktoken
import time
from transformers import AutoTokenizer

dotenv.load_dotenv()
print(os.getenv('GROQ_API_KEY') )


class ChatBot:
    def __init__(self):
        self.llm = OpenAI(
            api_key=os.getenv('GROQ_API_KEY'),
            base_url='https://api.groq.com/openai/v1'
        )

        # history of messages exchanged between the user and the bot
        self.messages = [
            {
                'role': 'system',
                'content': '''You are a helpful assistant.Your name is AmansBot.
                Introduce yourself in the first message. give short and helpful answers.'''
            }
        ]         

        self.total_tokens = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def bot(self,message):

        # Step 1: Add user's message to history
        self.messages.append({
            "role": "user",
            "content": message
        })

        # Step 2: Send conversation history to LLM
        response = self.llm.chat.completions.create(
            model='openai/gpt-oss-20b',
            messages=self.messages,
            stream=True  # Enable streaming of the response
        )

        response_text = ''
        for chunk in response:
            if chunk.choices:
                delta = chunk.choices[0].delta.content  # Access the content of the chunk
                if delta:
                    print(delta, end='', flush=True)  # Print the chunk content without a newline 
                    response_text += delta
                    time.sleep(0.05)
                

            if chunk.usage:
                self.total_tokens += chunk.usage.total_tokens
                self.input_tokens += chunk.usage.prompt_tokens
                self.output_tokens += chunk.usage.completion_tokens
        
        print()

    
        # Add AI response to history
        self.messages.append({
            "role": "assistant",
            "content": response_text
        }) 


        return response_text
        

    def chat(self):
        encoding = AutoTokenizer.from_pretrained('meta-llama/Llama-3.1-8B')  # Initialize the tokenizer for counting tokens
        while True:
            user_input = input('Ask me anything: (type "q" to terminate): ').strip().lower() # strip() removes leading and trailing whitespace, lower() converts to lowercase
            
            if user_input == 'q':
                print('Goodbye!')
                break

            token_count=len(encoding.encode(user_input))

            if token_count>10:
                print(f'Your input has {token_count} tokens. Please limit your input to 10 tokens or less.')
                continue

            if self.total_tokens > 2000:
                print(f'You have exceeded the total token limit of 2000 tokens today.')
                break

            self.bot(user_input)


    def report(self):
        for message in self.messages:
            print(message)
        print(f'TotaConsumed: {self.total_tokens}')
        print(f'$ {(self.input_tokens * 0.05 + self.output_tokens * 0.08) / 1_000_000}')
        

def main():
    bot = ChatBot()
    bot.chat()
    bot.report()


if __name__ == '__main__':
    main()