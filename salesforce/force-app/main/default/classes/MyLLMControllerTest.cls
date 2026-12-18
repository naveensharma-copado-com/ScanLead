@IsTest
private class MyLLMControllerTest {

    private class MockModel implements HttpCalloutMock {
        Integer status;
        String body;
        MockModel(Integer status, String body) { this.status = status; this.body = body; }
        public HttpResponse respond(HttpRequest req) {
            System.assertEquals('callout:MyLLM/v1/generate', req.getEndpoint());
            System.assertEquals('POST', req.getMethod());
            Map<String, Object> sent = (Map<String, Object>) JSON.deserializeUntyped(req.getBody());
            System.assertEquals('ROMEO:', sent.get('prompt'));
            HttpResponse res = new HttpResponse();
            res.setStatusCode(status);
            res.setBody(body);
            return res;
        }
    }

    @IsTest
    static void returnsCompletion() {
        Test.setMock(HttpCalloutMock.class, new MockModel(200, '{"completion": " Good morrow."}'));
        Test.startTest();
        String text = MyLLMController.generate('ROMEO:', 50, 0.5);
        Test.stopTest();
        System.assertEquals(' Good morrow.', text);
    }

    @IsTest
    static void reportsBadApiKey() {
        Test.setMock(HttpCalloutMock.class, new MockModel(401, '{"error": "unauthorized"}'));
        try {
            MyLLMController.callModel('ROMEO:', null, null);
            System.assert(false, 'expected an exception');
        } catch (MyLLMController.MyLLMException e) {
            System.assert(e.getMessage().contains('API key'));
        }
    }

    @IsTest
    static void surfacesErrorsToLwc() {
        Test.setMock(HttpCalloutMock.class, new MockModel(500, 'boom'));
        try {
            MyLLMController.generate('ROMEO:', null, null);
            System.assert(false, 'expected an exception');
        } catch (AuraHandledException e) {
            System.assert(true);
        }
    }

    @IsTest
    static void rejectsBlankPrompt() {
        try {
            MyLLMController.callModel('  ', null, null);
            System.assert(false, 'expected an exception');
        } catch (MyLLMController.MyLLMException e) {
            System.assert(e.getMessage().contains('prompt'));
        }
    }

    @IsTest
    static void invocableAction() {
        Test.setMock(HttpCalloutMock.class, new MockModel(200, '{"completion": "Hi"}'));
        MyLLMAction.Request r = new MyLLMAction.Request();
        r.prompt = 'ROMEO:';
        Test.startTest();
        List<MyLLMAction.Response> out = MyLLMAction.generate(new List<MyLLMAction.Request>{ r });
        Test.stopTest();
        System.assertEquals('Hi', out[0].completion);
    }
}
