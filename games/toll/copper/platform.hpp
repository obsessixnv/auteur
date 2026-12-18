#pragma once
#include "math.hpp"
#include <epoxy/gl.h>
#include <epoxy/egl.h>
#include <SDL.h>
#include <png.h>

constexpr int W=1280,H=720;
constexpr float ratio=float(W)/H;
struct Platform {
    bool hidden=false;
    SDL_Window *window=nullptr;
    SDL_GLContext context=nullptr;
    EGLDisplay egl=EGL_NO_DISPLAY;
    EGLContext eglCtx=EGL_NO_CONTEXT;
    EGLSurface surface=EGL_NO_SURFACE;
    void open(bool headless,bool full=false,bool vsync=true){
        hidden=headless;
        if(!hidden){
            if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_EVENTS))fail(SDL_GetError());
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION,3);
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION,3);
            SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK,SDL_GL_CONTEXT_PROFILE_CORE);
            SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER,1);
            SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE,24);
            window=SDL_CreateWindow("The Last Toll", SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,W,H,
                SDL_WINDOW_OPENGL|SDL_WINDOW_RESIZABLE|SDL_WINDOW_ALLOW_HIGHDPI|(full?SDL_WINDOW_FULLSCREEN_DESKTOP:0));
            if(!window)fail(SDL_GetError());
            SDL_SetWindowMinimumSize(window,640,360);
            context=SDL_GL_CreateContext(window);
            if(!context)fail(SDL_GetError());
            SDL_GL_SetSwapInterval(vsync?1:0);
            SDL_SetRelativeMouseMode(SDL_TRUE);
        } else {
            // An off-screen pbuffer. No display server or audio device needed.
            auto query=(PFNEGLQUERYDEVICESEXTPROC)eglGetProcAddress("eglQueryDevicesEXT");
            auto platform=(PFNEGLGETPLATFORMDISPLAYEXTPROC)eglGetProcAddress("eglGetPlatformDisplayEXT");
            EGLint n=0,count=0;
            EGLDeviceEXT devices[16];
            if(query&&platform) query(16,devices,&n);
            for(int i=0;i<=n;i++){
                EGLDisplay disp=i<n ? platform(EGL_PLATFORM_DEVICE_EXT,devices[i],nullptr) :
                    platform?platform(EGL_PLATFORM_SURFACELESS_MESA,nullptr,nullptr):EGL_NO_DISPLAY;
                if(disp==EGL_NO_DISPLAY||!eglInitialize(disp,nullptr,nullptr))continue;
                if(!eglBindAPI(EGL_OPENGL_API)){eglTerminate(disp);continue;}
                const EGLint attr[]={EGL_SURFACE_TYPE,EGL_PBUFFER_BIT,EGL_RENDERABLE_TYPE,EGL_OPENGL_BIT,
                    EGL_RED_SIZE,8,EGL_GREEN_SIZE,8,EGL_BLUE_SIZE,8,EGL_NONE};
                EGLConfig cfg;
                if(!eglChooseConfig(disp,attr,&cfg,1,&count)||!count){eglTerminate(disp);continue;}
                const EGLint ca[]={EGL_CONTEXT_MAJOR_VERSION,3,EGL_CONTEXT_MINOR_VERSION,3,
                    EGL_CONTEXT_OPENGL_PROFILE_MASK,EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT,EGL_NONE};
                const EGLint sa[]={EGL_WIDTH,1,EGL_HEIGHT,1,EGL_NONE};
                eglCtx=eglCreateContext(disp,cfg,EGL_NO_CONTEXT,ca);
                surface=eglCreatePbufferSurface(disp,cfg,sa);
                if(eglCtx!=EGL_NO_CONTEXT&&surface!=EGL_NO_SURFACE&&eglMakeCurrent(disp,surface,surface,eglCtx)){
                    egl=disp;break;
                }
                eglTerminate(disp);
            }
            if(egl==EGL_NO_DISPLAY)fail("Off-screen OpenGL 3.3 unavailable");
        }
        fprintf(stderr,"GPU: %s (%s)\n",glGetString(GL_RENDERER),glGetString(GL_VERSION));
        if(epoxy_gl_version()<33)fail("Requires OpenGL 3.3");
    }
    void present(GLuint source){
        if(!window)return;
        int w,h;SDL_GL_GetDrawableSize(window,&w,&h);
        int sx=min(w,int(h*ratio+.5f)),sy=min(h,int(w/ratio+.5f));
        int dx=(w-sx)/2,dy=(h-sy)/2;
        glBindFramebuffer(GL_READ_FRAMEBUFFER,source);
        glBindFramebuffer(GL_DRAW_FRAMEBUFFER,0);
        glClearColor(0,0,0,1);glClear(GL_COLOR_BUFFER_BIT);
        glBlitFramebuffer(0,0,W,H,dx,dy,dx+sx,dy+sy,GL_COLOR_BUFFER_BIT,GL_LINEAR);
        SDL_GL_SwapWindow(window);
    }
    void close(){
        if(window){SDL_GL_DeleteContext(context);SDL_DestroyWindow(window);SDL_Quit();}
        if(egl!=EGL_NO_DISPLAY){
            eglMakeCurrent(egl,EGL_NO_SURFACE,EGL_NO_SURFACE,EGL_NO_CONTEXT);
            eglDestroyContext(egl,eglCtx);
            eglDestroySurface(egl,surface);
            eglTerminate(egl);
        }
    }
};
inline vector<uint8_t> readFrame(GLuint source){
    glBindFramebuffer(GL_READ_FRAMEBUFFER,source);
    vector<uint8_t> pixels(W*H*3);
    glReadPixels(0,0,W,H,GL_RGB,GL_UNSIGNED_BYTE,pixels.data());
    for(int y=0;y<H/2;y++)std::swap_ranges(pixels.begin()+y*W*3,pixels.begin()+(y+1)*W*3,pixels.begin()+(H-1-y)*W*3);
    return pixels;
}
inline void savePNG(const string& path,const vector<uint8_t>& pixels){
    png_image img{};img.version=PNG_IMAGE_VERSION;img.width=W;img.height=H;img.format=PNG_FORMAT_RGB;img.flags=PNG_IMAGE_FLAG_FAST;
    if(!png_image_write_to_file(&img,path.c_str(),false,pixels.data(),0,nullptr)) fail("Cannot write "+path);
}
