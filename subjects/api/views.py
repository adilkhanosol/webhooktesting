from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
import subprocess
import os
import getpass


class HelloView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"message": "Hello there"}, status=507)


class WebhookView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        # /usr/scripts/webhook-script.sh
        test = subprocess.run(["/deploy_scripts/webhook-script.sh"])
        # print()
        # print(os.getcwd())
        # return {"status": "success"}
        return Response({"message": f"{test} webhook initiated 💃"}, status=200)


class QuestionView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"message": "Question views"}, status=505)
