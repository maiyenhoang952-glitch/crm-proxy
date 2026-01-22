from fastapi import FastAPI, Request
import time
import uuid
import base64
import requests
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256

app = FastAPI()

# === 配置区域 (已帮您填好) ===
# 目标 CRM 接口地址 (查询治疗记录)
CRM_API_URL = "https://cdyizhi.hospital.realmerit.com.cn/api/v1/tpos/treat/already-treated-page"
# 账号
ACCOUNT = "yizhi"
# 私钥 (直接使用了您提供的内容)
PRIVATE_KEY_STR = """MIICdQIBADANBgkqhkiG9w0BAQEFAASCAl8wggJbAgEAAoGBAKPiQv6VXBkNIOsrc/oYZc6KKprg3wVeuVe/oMjAkc/lRgK4dWuMi7gE77K6KukOFNOgd4vweW0SIUi3B5Twp9fEBZlEJkwxnJoGirIGRD0fDOqJsr2sCC7XVsfx4l2N65Yrv1qj5pipiai965hh9A+qjNAu9X/8OStMSHH3SBFXAgMBAAECgYAYDbaNjTiGSMIDIk6Ub45JwUe9kbHKJPwJIAwmSvVb0Sf0cERzs54yNS9FSUPRDwsJgKzrMjFwS8/sz0himOvZaDb6uQ7AuyfR7aLuR+AHMh5UOj67w8cEE3OVFJQayaiy1SGUqEjE0Q72G42g+yl8jvRgTbik0WiD5vXpm452KQJBANQpEukRrByOp+H9zHxlVL4NYJiioR1VyALsvtpmIK8qg+9a0lPVe0Ed5ku5cn+doWlNkiS66odJIW8QewhaNgMCQQDFv2/48S5c82jUO6xFOZs4lY1+Hj5KVNSuC8EtK7h/mKGpyrWPZZXCztbKxjbKIg/REh/v2xQVtDO3HL/9U1EdAkAFFfL5GU5Z5OWLWk0jkj5EzAdLwWJBVMQVpd0xWQ9hg5BkFXZDQjPRLMlPeWOQQZQT9SMStFRY59zgT7HTUm5HAkB7drkcfsjps/fhephmaD8npwg+k/dkRW68dA5ae4+n6s4UysFtFInapXWqCPOwZG/nox9ZjDkQDAC19TdRnTFpAkAzDEw6EokUEq/7hiyaRVxtrau2YBA39XY1Zva5lC57JZNW5jUKTB080Lp4QGrSGcgELnseQ+Yeh9k6vcey01QC"""

def get_sign_headers():
    """生成 TPOS 鉴权所需的 4 个 Header"""
    try:
        # 1. 格式化私钥 (自动补全头尾)
        if not PRIVATE_KEY_STR.strip().startswith("-----"):
            formatted_key = f"-----BEGIN RSA PRIVATE KEY-----\n{PRIVATE_KEY_STR}\n-----END RSA PRIVATE KEY-----"
        else:
            formatted_key = PRIVATE_KEY_STR

        # 2. 生成时间戳和随机数
        timestamp = str(int(time.time()))
        nonce = uuid.uuid4().hex
        
        # 3. 拼接签名原串
        data_to_sign = f"{timestamp}&{nonce}"

        # 4. RSA 签名计算
        key = RSA.import_key(formatted_key)
        h = SHA256.new(data_to_sign.encode('utf-8'))
        signature = pkcs1_15.new(key).sign(h)
        sign_base64 = base64.b64encode(signature).decode('utf-8')

        return {
            "tpos-timestamp": timestamp,
            "tpos-account": ACCOUNT,
            "tpos-nonce-str": nonce,
            "tpos-sign": sign_base64
        }
    except Exception as e:
        print(f"签名生成错误: {e}")
        return None

@app.get("/api/query")
def query_crm(phone: str):
    """
    Dify 调用的接口
    输入: phone (手机号)
    输出: CRM 的原始数据
    """
    if not phone:
        return {"code": 400, "msg": "缺少手机号参数"}

    # 1. 获取签名
    headers = get_sign_headers()
    if not headers:
        return {"code": 500, "msg": "服务器内部签名失败"}

    # 2. 准备发给 CRM 的参数 (注意：CRM要求参数名是 phoneNumber)
    params = {
        "phoneNumber": phone,
        "page": 1,
        "size": 20
    }

    try:
        # 3. 发起请求
        response = requests.get(CRM_API_URL, headers=headers, params=params, verify=False)
        # 4. 返回结果
        return response.json()
    except Exception as e:
        return {"code": 500, "msg": f"请求 CRM 失败: {str(e)}"}