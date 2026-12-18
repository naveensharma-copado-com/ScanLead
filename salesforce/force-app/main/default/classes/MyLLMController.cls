/**
 * Calls My LLM's REST endpoint (POST /v1/generate) through the MyLLM Named Credential.
 * The Named Credential holds the model's URL and adds "Authorization: Bearer <API key>".
 */
public with sharing class MyLLMController {

    public static final Integer DEFAULT_MAX_TOKENS = 200;

    @AuraEnabled
    public static String generate(String prompt, Integer maxNewTokens, Decimal temperature) {
        try {
            return callModel(prompt, maxNewTokens, temperature);
        } catch (MyLLMException e) {
            throw new AuraHandledException(e.getMessage());
        }
    }

    public static String callModel(String prompt, Integer maxNewTokens, Decimal temperature) {
        if (String.isBlank(prompt)) {
            throw new MyLLMException('Please type a prompt.');
        }
        Map<String, Object> body = new Map<String, Object>{
            'prompt' => prompt,
            'max_new_tokens' => maxNewTokens == null ? DEFAULT_MAX_TOKENS : maxNewTokens,
            'temperature' => temperature == null ? 0.8 : temperature
        };

        HttpRequest req = new HttpRequest();
        req.setEndpoint('callout:MyLLM/v1/generate');
        req.setMethod('POST');
        req.setHeader('Content-Type', 'application/json');
        req.setTimeout(120000); // free hosting can take ~1 min to wake up
        req.setBody(JSON.serialize(body));

        HttpResponse res;
        try {
            res = new Http().send(req);
        } catch (CalloutException e) {
            throw new MyLLMException('Could not reach My LLM: ' + e.getMessage());
        }
        if (res.getStatusCode() == 401) {
            throw new MyLLMException('My LLM rejected the API key. Check the MyLLM External Credential in Setup.');
        }
        if (res.getStatusCode() != 200) {
            throw new MyLLMException('My LLM returned HTTP ' + res.getStatusCode() + ': ' + res.getBody());
        }
        Map<String, Object> parsed = (Map<String, Object>) JSON.deserializeUntyped(res.getBody());
        return (String) parsed.get('completion');
    }

    public class MyLLMException extends Exception {}
}
