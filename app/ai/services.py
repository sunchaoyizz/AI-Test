import json
import datetime
import hashlib
import hmac
import base64
from typing import Optional, Dict, Any
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import httpx

from app.config.settings import settings
from app.ai.models import AIRequest, AIRequestType, AIRequestStatus
from app.ai.schemas import (
    AIRequestCreate, AIRequestUpdate,
    TextGenerationRequest, ImageGenerationRequest, VideoGenerationRequest
)

# 签名相关函数
def sign(key, msg):
    return hmac.new(key, msg.encode('utf-8'), hashlib.sha256).digest()

def getSignatureKey(key, dateStamp, regionName, serviceName):
    # 如果key是字符串，进行编码；如果是bytes，直接使用
    if isinstance(key, str):
        kDate = sign(key.encode('utf-8'), dateStamp)
    else:
        kDate = sign(key, dateStamp)
    kRegion = sign(kDate, regionName)
    kService = sign(kRegion, serviceName)
    kSigning = sign(kService, 'request')
    return kSigning

import urllib.parse

def formatQuery(parameters):
    request_parameters_init = ''
    for key in sorted(parameters):
        # URL-encode both key and value
        encoded_key = urllib.parse.quote(key, safe='')
        encoded_value = urllib.parse.quote(parameters[key], safe='')
        request_parameters_init += encoded_key + '=' + encoded_value + '&'
    request_parameters = request_parameters_init[:-1]
    return request_parameters

async def signV4Request(access_key, secret_key, service, region, endpoint, method, req_query, req_body):
    try:
        if access_key is None or secret_key is None:
            raise HTTPException(status_code=401, detail="No access key is available")

        # 按照火山引擎官方示例实现
        t = datetime.datetime.utcnow()
        current_date = t.strftime('%Y%m%dT%H%M%SZ')
        datestamp = t.strftime('%Y%m%d')
        canonical_uri = '/'
        canonical_querystring = req_query
        host = endpoint.replace('https://', '')
        # 处理空请求体
        if not req_body:
            payload_hash = hashlib.sha256(b'').hexdigest()
            signed_headers = 'host;x-content-sha256;x-date'
            content_type = ''
            canonical_headers = 'host:' + host + '\n' + 'x-content-sha256:' + payload_hash + '\n' + 'x-date:' + current_date + '\n'
        else:
            payload_hash = hashlib.sha256(req_body.encode('utf-8')).hexdigest()
            signed_headers = 'content-type;host;x-content-sha256;x-date'
            content_type = 'application/json'
            canonical_headers = 'content-type:' + content_type + '\n' + 'host:' + host + '\n' + 'x-content-sha256:' + payload_hash + '\n' + 'x-date:' + current_date + '\n'
        canonical_request = method + '\n' + canonical_uri + '\n' + canonical_querystring + '\n' + canonical_headers + '\n' + signed_headers + '\n' + payload_hash

        algorithm = 'HMAC-SHA256'
        credential_scope = datestamp + '/' + region + '/' + service + '/' + 'request'
        string_to_sign = algorithm + '\n' + current_date + '\n' + credential_scope + '\n' + hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()

        # 生成签名密钥
        signing_key = getSignatureKey(secret_key, datestamp, region, service)
        signature = hmac.new(signing_key, (string_to_sign).encode('utf-8'), hashlib.sha256).hexdigest()

        authorization_header = algorithm + ' ' + 'Credential=' + access_key + '/' + credential_scope + ', ' + 'SignedHeaders=' + signed_headers + ', ' + 'Signature=' + signature

        # 打印调试信息
        print(f"Canonical request: {canonical_request}")
        print(f"String to sign: {string_to_sign}")
        print(f"Signature: {signature}")
        print(f"Authorization header: {authorization_header}")

        # 构建headers
        headers = {
            'X-Date': current_date,
            'Authorization': authorization_header,
            'X-Content-Sha256': payload_hash
        }
        # 只有当content_type不为空时才添加
        if content_type:
            headers['Content-Type'] = content_type

        request_url = endpoint + '?' + canonical_querystring
        return request_url, headers
    except Exception as e:
        print(f"Error in signV4Request: {str(e)}")
        import traceback
        print(traceback.format_exc())
        raise


class AIService:
    @staticmethod
    async def create_ai_request(db: AsyncSession, request_data: AIRequestCreate, user_id: int) -> AIRequest:
        db_request = AIRequest(
            user_id=user_id,
            prompt=request_data.prompt,
            request_type=request_data.request_type,
            status=AIRequestStatus.PENDING
        )
        db.add(db_request)
        await db.commit()
        await db.refresh(db_request)
        return db_request
    
    @staticmethod
    async def get_ai_request(db: AsyncSession, request_id: int) -> Optional[AIRequest]:
        result = await db.execute(select(AIRequest).where(AIRequest.id == request_id))
        return result.scalars().first()
    
    @staticmethod
    async def update_ai_request(db: AsyncSession, request_id: int, request_update: AIRequestUpdate) -> Optional[AIRequest]:
        db_request = await AIService.get_ai_request(db, request_id)
        if not db_request:
            return None
        
        update_data = request_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_request, field, value)
        
        await db.commit()
        await db.refresh(db_request)
        return db_request
    
    @staticmethod
    async def generate_text(db: AsyncSession, request_data: TextGenerationRequest, user_id: int) -> Dict[str, Any]:
        # 创建AI请求记录
        ai_request = await AIService.create_ai_request(
            db, 
            AIRequestCreate(
                prompt=request_data.prompt,
                request_type=AIRequestType.TEXT
            ),
            user_id
        )
        
        try:
            # 实际项目中，这里应该调用豆包API进行文字生成
            # 这里只是模拟生成结果
            # 模拟API调用
            # response = requests.post(
            #     "https://api.doubao.com/v1/text/generation",
            #     headers={"Authorization": f"Bearer {settings.doubao_api_key}"},
            #     json={
            #         "model": settings.doubao_model,
            #         "prompt": request_data.prompt,
            #         "max_tokens": request_data.max_tokens,
            #         "temperature": request_data.temperature
            #     }
            # )
            # response.raise_for_status()
            # result = response.json()
            # generated_text = result["text"]
            
            # 模拟生成的文本
            generated_text = f"This is a generated response for your prompt: {request_data.prompt}"
            
            # 更新请求状态
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.COMPLETED,
                    result=generated_text
                )
            )
            
            return {
                "text": generated_text,
                "request_id": ai_request.id
            }
        except Exception as e:
            # 更新请求状态为失败
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.FAILED,
                    error_message=str(e)
                )
            )
            raise HTTPException(status_code=500, detail=f"Text generation failed: {str(e)}")
    
    @staticmethod
    async def generate_image(db: AsyncSession, request_data: ImageGenerationRequest, user_id: int) -> Dict[str, Any]:
        # 创建AI请求记录
        ai_request = await AIService.create_ai_request(
            db, 
            AIRequestCreate(
                prompt=request_data.prompt,
                request_type=AIRequestType.IMAGE
            ),
            user_id
        )
        
        try:
            # 构建查询参数
            query_params = {
                'Action': settings.jimeng_api_action,
                'Version': settings.jimeng_api_version,
            }
            formatted_query = formatQuery(query_params)
            
            # 解析图片尺寸
            size = request_data.size
            width, height = 1328, 1328  # 默认尺寸
            if size == "1024x1024":
                width, height = 1024, 1024
            elif size == "1024x1536":
                width, height = 1024, 1536
            elif size == "1536x1024":
                width, height = 1536, 1024
            elif size == "1472x1104":
                width, height = 1472, 1104
            elif size == "1584x1056":
                width, height = 1584, 1056
            elif size == "1664x936":
                width, height = 1664, 936
            elif size == "2016x864":
                width, height = 2016, 864
            elif size == "2048x2048":
                width, height = 2048, 2048
            elif size == "2304x1728":
                width, height = 2304, 1728
            elif size == "2496x1664":
                width, height = 2496, 1664
            elif size == "2560x1440":
                width, height = 2560, 1440
            elif size == "3024x1296":
                width, height = 3024, 1296
            
            # 构建请求体，限制提示词长度以避免API错误
            # 根据即梦AI文生图3.0接口要求，提示词最长不超过800字符
            prompt = request_data.prompt
            if len(prompt) > 800:
                prompt = prompt[:800]
                print(f"Prompt truncated to 800 characters: {prompt[:50]}...")
            
            body_params = {
                "req_key": "jimeng_t2i_v30",  # 固定值
                "prompt": prompt,
                "use_pre_llm": getattr(request_data, "use_pre_llm", True),  # 文本扩写
                "seed": getattr(request_data, "seed", -1),  # 随机种子
                "width": width,
                "height": height
            }
            formatted_body = json.dumps(body_params, ensure_ascii=False)
            print(f"Request body: {formatted_body}")
            
            # 使用配置的端点
            api_endpoint = settings.jimeng_api_url
            print(f"Using API endpoint: {api_endpoint}")
            
            # 生成签名和请求URL
            request_url, headers = await signV4Request(
                settings.jimeng_access_key,
                settings.jimeng_secret_key,
                settings.jimeng_api_service,
                settings.jimeng_api_region,
                api_endpoint,
                'POST',
                formatted_query,
                formatted_body
            )
            
            # 打印请求信息
            print(f"Request URL: {request_url}")
            print(f"Headers: {headers}")
            
            # 发送请求
            async with httpx.AsyncClient(timeout=30.0) as client:
                try:
                    response = await client.post(
                        request_url,
                        headers=headers,
                        data=formatted_body
                    )
                    
                    # 打印响应状态和内容
                    print(f"Response status: {response.status_code}")
                    print(f"Response content: {response.content}")
                    
                    response.raise_for_status()
                    result = response.json()
                    
                    # 打印结果
                    print(f"Result: {result}")
                    
                    # 检查响应是否成功
                    status_code = result.get("status", result.get("code"))
                    if status_code != 10000:
                        # 错误码映射表
                        error_messages = {
                            50411: "输入图片前审核未通过",
                            50511: "输出图片后审核未通过",
                            50412: "输入文本前审核未通过",
                            50512: "输出文本后审核未通过",
                            50413: "输入文本含敏感词、版权词等审核不通过",
                            50518: "输入版权图前审核未通过",
                            50519: "输出版权图后审核未通过",
                            50520: "审核服务异常",
                            50521: "版权词服务异常",
                            50522: "版权图服务异常",
                            50429: "请求频率过高，请稍后再试",
                            50430: "并发请求数超限，请稍后再试",
                            50500: "内部错误",
                            50501: "内部算法错误"
                        }
                        error_message = error_messages.get(status_code, result.get('message', '未知错误'))
                        # 直接返回错误信息，不添加前缀
                        raise HTTPException(status_code=500, detail=error_message)
                    
                    # 打印完整的响应数据
                    print(f"Full response data: {json.dumps(result, indent=2)}")
                    
                    # 获取图片URL
                    if "data" in result:
                        data = result["data"]
                        print(f"Data type: {type(data)}")
                        print(f"Data keys: {list(data.keys()) if isinstance(data, dict) else 'Not a dict'}")
                        
                        # 直接尝试获取图像数据，不管它在哪里
                        if isinstance(data, dict):
                            # 尝试从data.binary_data_base64中获取base64编码的图像
                            if "binary_data_base64" in data:
                                binary_data = data["binary_data_base64"]
                                print(f"Found binary_data_base64 field: {type(binary_data)}")
                                if isinstance(binary_data, list) and len(binary_data) > 0:
                                    # 获取第一个base64编码的图像
                                    base64_image = binary_data[0]
                                    print(f"Base64 image found, length: {len(base64_image)}")
                                    # 转换为Data URL格式
                                    image_url = f"data:image/png;base64,{base64_image}"
                                    print(f"Image URL (Data URL): {image_url[:50]}...")  # 只打印前50个字符
                                else:
                                    raise HTTPException(status_code=500, detail="No image returned")
                            # 尝试从data.images中获取base64编码的图像
                            elif "images" in data:
                                images = data["images"]
                                print(f"Found images field: {type(images)}")
                                if isinstance(images, list) and len(images) > 0:
                                    # 获取第一个base64编码的图像
                                    base64_image = images[0]
                                    print(f"Base64 image found, length: {len(base64_image)}")
                                    # 转换为Data URL格式
                                    image_url = f"data:image/png;base64,{base64_image}"
                                    print(f"Image URL (Data URL): {image_url[:50]}...")  # 只打印前50个字符
                                else:
                                    raise HTTPException(status_code=500, detail="No image returned")
                            # 优先从data中直接获取image_urls
                            elif "image_urls" in data:
                                image_urls = data["image_urls"]
                                if isinstance(image_urls, list) and len(image_urls) > 0:
                                    image_url = image_urls[0]
                                    print(f"Image URL from data.image_urls: {image_url}")
                                else:
                                    raise HTTPException(status_code=500, detail="No image URL returned")
                            # 尝试从data.result中获取
                            elif "result" in data:
                                result_field = data["result"]
                                print(f"Result field type: {type(result_field)}")
                                print(f"Result field: {result_field}")
                                
                                # 尝试base64解码
                                try:
                                    import base64
                                    decoded_result = base64.b64decode(result_field)
                                    print(f"Decoded result: {decoded_result}")
                                    
                                    # 解析解码后的JSON
                                    parsed_result = json.loads(decoded_result)
                                    print(f"Parsed result type: {type(parsed_result)}")
                                    print(f"Parsed result: {parsed_result}")
                                    
                                    # 提取图片URL
                                    if isinstance(parsed_result, dict):
                                        # 检查是否有primary_array字段
                                        if "primary_array" in parsed_result:
                                            primary_array = parsed_result["primary_array"]
                                            if isinstance(primary_array, list) and len(primary_array) > 0:
                                                # 检查第一个元素是否有image_url字段
                                                if isinstance(primary_array[0], dict) and "image_url" in primary_array[0]:
                                                    image_url = primary_array[0]["image_url"]
                                                    print(f"Image URL: {image_url}")
                                                else:
                                                    # 尝试直接使用第一个元素作为URL
                                                    image_url = primary_array[0]
                                                    print(f"Image URL: {image_url}")
                                        elif "image_url" in parsed_result:
                                            # 直接从字典中获取image_url
                                            image_url = parsed_result["image_url"]
                                            print(f"Image URL: {image_url}")
                                        elif "images" in parsed_result:
                                            # 检查是否有images数组
                                            images = parsed_result["images"]
                                            if isinstance(images, list) and len(images) > 0:
                                                # 检查第一个元素是否有image_url字段
                                                if isinstance(images[0], dict) and "image_url" in images[0]:
                                                    image_url = images[0]["image_url"]
                                                    print(f"Image URL: {image_url}")
                                                else:
                                                    # 尝试直接使用第一个元素作为URL
                                                    image_url = images[0]
                                                    print(f"Image URL: {image_url}")
                                        else:
                                            raise HTTPException(status_code=500, detail="No image URL returned")
                                    elif isinstance(parsed_result, list) and len(parsed_result) > 0:
                                        # 检查第一个元素是否有image_url字段
                                        if isinstance(parsed_result[0], dict) and "image_url" in parsed_result[0]:
                                            image_url = parsed_result[0]["image_url"]
                                            print(f"Image URL: {image_url}")
                                        else:
                                            # 尝试直接使用第一个元素作为URL
                                            image_url = parsed_result[0]
                                            print(f"Image URL: {image_url}")
                                    else:
                                        raise HTTPException(status_code=500, detail="No image URL returned")
                                except Exception as e:
                                    print(f"Error parsing result: {str(e)}")
                                    raise HTTPException(status_code=500, detail="No image URL returned")
                            else:
                                raise HTTPException(status_code=500, detail="No image returned")
                        else:
                            raise HTTPException(status_code=500, detail="Data is not a dictionary")
                    else:
                        raise HTTPException(status_code=500, detail="No image returned")
                except httpx.HTTPError as e:
                    print(f"HTTP error in API request: {str(e)}")
                    import traceback
                    print(traceback.format_exc())
                    # 处理HTTP错误
                    if e.response:
                        error_data = e.response.json()
                        status_code = error_data.get("status", error_data.get("code"))
                        # 错误码映射表
                        error_messages = {
                            50411: "输入图片前审核未通过",
                            50511: "输出图片后审核未通过",
                            50412: "输入文本前审核未通过",
                            50512: "输出文本后审核未通过",
                            50413: "输入文本含敏感词、版权词等审核不通过",
                            50518: "输入版权图前审核未通过",
                            50519: "输出版权图后审核未通过",
                            50520: "审核服务异常",
                            50521: "版权词服务异常",
                            50522: "版权图服务异常",
                            50429: "请求频率过高，请稍后再试",
                            50430: "并发请求数超限，请稍后再试",
                            50500: "内部错误",
                            50501: "内部算法错误"
                        }
                        error_message = error_messages.get(status_code, error_data.get('message', 'API请求失败'))
                        # 直接返回错误信息，不添加前缀
                        raise HTTPException(status_code=500, detail=error_message)
                    raise
                except Exception as e:
                    print(f"Error in API request: {str(e)}")
                    import traceback
                    print(traceback.format_exc())
                    raise
            
            # 更新请求状态
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.COMPLETED,
                    result=image_url
                )
            )
            
            return {
                "image_url": image_url,
                "request_id": ai_request.id
            }
        except HTTPException as e:
            # 如果是HTTPException，直接重新抛出，不做处理
            # 更新请求状态为失败
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.FAILED,
                    error_message=str(e.detail)
                )
            )
            # 打印详细错误信息
            import traceback
            print(f"Image generation error: {str(e.detail)}")
            print(traceback.format_exc())
            raise
        except Exception as e:
            # 更新请求状态为失败
            error_message = str(e)
            print(f"Outer exception error message: '{error_message}'")
            print(f"Type of e: {type(e)}")
            
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.FAILED,
                    error_message=error_message
                )
            )
            # 打印详细错误信息
            import traceback
            print(f"Image generation error: {error_message}")
            print(traceback.format_exc())
            # 直接返回错误信息，不添加前缀
            raise HTTPException(status_code=500, detail=error_message)
    
    @staticmethod
    async def generate_video(db: AsyncSession, request_data: VideoGenerationRequest, user_id: int) -> Dict[str, Any]:
        # 创建AI请求记录
        ai_request = await AIService.create_ai_request(
            db, 
            AIRequestCreate(
                prompt=request_data.prompt,
                request_type=AIRequestType.VIDEO
            ),
            user_id
        )
        
        try:
            # 实际项目中，这里应该调用豆包API进行视频生成
            # 这里只是模拟生成结果
            # 模拟API调用
            # response = requests.post(
            #     "https://api.doubao.com/v1/video/generation",
            #     headers={"Authorization": f"Bearer {settings.doubao_api_key}"},
            #     json={
            #         "model": settings.doubao_model,
            #         "prompt": request_data.prompt,
            #         "duration": request_data.duration,
            #         "resolution": request_data.resolution
            #     }
            # )
            # response.raise_for_status()
            # result = response.json()
            # video_url = result["video_url"]
            
            # 模拟生成的视频URL
            video_url = f"https://example.com/videos/generated?prompt={request_data.prompt.replace(' ', '%20')}&duration={request_data.duration}&resolution={request_data.resolution}"
            
            # 更新请求状态
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.COMPLETED,
                    result=video_url
                )
            )
            
            return {
                "video_url": video_url,
                "request_id": ai_request.id
            }
        except Exception as e:
            # 更新请求状态为失败
            await AIService.update_ai_request(
                db,
                ai_request.id,
                AIRequestUpdate(
                    status=AIRequestStatus.FAILED,
                    error_message=str(e)
                )
            )
            raise HTTPException(status_code=500, detail=f"Video generation failed: {str(e)}")
