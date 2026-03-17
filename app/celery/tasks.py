from app.celery import celery_app
from app.ai.services import AIService
from app.payments.services import PaymentService
from sqlalchemy.orm import Session
from app.database.session import get_db
import time


@celery_app.task
def process_ai_text_generation(request_id: int, prompt: str, max_tokens: int, temperature: float):
    """处理文字生成任务"""
    db: Session = next(get_db())
    try:
        # 实际项目中，这里应该调用豆包API进行文字生成
        # 模拟处理时间
        time.sleep(2)
        
        # 模拟生成的文本
        generated_text = f"This is a generated response for your prompt: {prompt}"
        
        # 更新请求状态
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.COMPLETED,
                result=generated_text
            )
        )
        return generated_text
    except Exception as e:
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.FAILED,
                error_message=str(e)
            )
        )
        raise


@celery_app.task
def process_ai_image_generation(request_id: int, prompt: str, size: str, quality: str):
    """处理图片生成任务"""
    db: Session = next(get_db())
    try:
        # 实际项目中，这里应该调用豆包API进行图片生成
        # 模拟处理时间
        time.sleep(5)
        
        # 模拟生成的图片URL
        image_url = f"https://example.com/images/generated?prompt={prompt.replace(' ', '%20')}&size={size}"
        
        # 更新请求状态
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.COMPLETED,
                result=image_url
            )
        )
        return image_url
    except Exception as e:
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.FAILED,
                error_message=str(e)
            )
        )
        raise


@celery_app.task
def process_ai_video_generation(request_id: int, prompt: str, duration: int, resolution: str):
    """处理视频生成任务"""
    db: Session = next(get_db())
    try:
        # 实际项目中，这里应该调用豆包API进行视频生成
        # 模拟处理时间
        time.sleep(10)
        
        # 模拟生成的视频URL
        video_url = f"https://example.com/videos/generated?prompt={prompt.replace(' ', '%20')}&duration={duration}&resolution={resolution}"
        
        # 更新请求状态
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.COMPLETED,
                result=video_url
            )
        )
        return video_url
    except Exception as e:
        from app.ai.schemas import AIRequestUpdate
        from app.ai.models import AIRequestStatus
        AIService.update_ai_request(
            db,
            request_id,
            AIRequestUpdate(
                status=AIRequestStatus.FAILED,
                error_message=str(e)
            )
        )
        raise


@celery_app.task
def process_payment_callback(order_id: str, transaction_id: str, status: str):
    """处理支付回调任务"""
    db: Session = next(get_db())
    try:
        # 实际项目中，这里应该处理支付回调的业务逻辑
        # 模拟处理时间
        time.sleep(1)
        
        # 更新支付状态
        from app.payments.models import PaymentStatus
        PaymentService.process_payment_callback(
            db,
            order_id,
            transaction_id,
            PaymentStatus(status)
        )
        return "Payment callback processed successfully"
    except Exception as e:
        # 记录错误
        print(f"Error processing payment callback: {str(e)}")
        raise


@celery_app.task
def send_email(email: str, subject: str, body: str):
    """发送邮件任务"""
    try:
        # 实际项目中，这里应该调用邮件发送服务
        # 模拟处理时间
        time.sleep(1)
        print(f"Sending email to {email} with subject: {subject}")
        return "Email sent successfully"
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        raise
